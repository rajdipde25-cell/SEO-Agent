"""Regression test for the event-loop-blocking fix in `evaluate_scan_alerts`.

Before the fix, `SMTPEmail.send`/`SlackWebhook.send`/`DiscordWebhook.send` were
called directly on the event loop; since those methods do blocking I/O
(`smtplib`, sync `httpx.post`), a slow SMTP server or webhook would stall the
whole Celery worker event loop for every other task. Wrapping each call in
`asyncio.to_thread` (app/monitoring/alerts.py) moves that blocking work off
the loop.

This test proves the fix by making all three `send()` methods block via
`time.sleep`, running `evaluate_scan_alerts` concurrently with a "heartbeat"
coroutine that increments a counter every 5ms, and asserting the heartbeat
keeps ticking while the alert dispatch is in flight — i.e. the loop stayed
responsive instead of stalling for the full ~150ms of blocking sends.
"""

from __future__ import annotations

import asyncio
import time
import uuid

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.enums import Severity
from app.models import Base
from app.models.hierarchy import Website
from app.models.issue import CategoryScore, Issue
from app.models.notification import NotificationRule
from app.models.scan import Scan
from app.integrations.notifications import DiscordWebhook, SendResult, SlackWebhook, SMTPEmail
from app.monitoring import alerts as alerts_module

SEND_DELAY_SECONDS = 0.05


@pytest_asyncio.fixture
async def alerts_db(monkeypatch: pytest.MonkeyPatch):
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    session_factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    monkeypatch.setattr(alerts_module, "AsyncSessionLocal", session_factory)

    async with session_factory() as session:
        website = Website(id=uuid.uuid4(), project_id=uuid.uuid4(), name="Site", root_url="https://example.com")
        session.add(website)
        await session.flush()

        scan = Scan(id=uuid.uuid4(), website_id=website.id)
        session.add(scan)
        await session.flush()

        session.add(CategoryScore(scan_id=scan.id, category="overall_health", score=42.0))
        session.add(
            Issue(
                scan_id=scan.id,
                rule_id="test.critical",
                category="security",
                plugin_id="security",
                title="Critical test issue",
                description="d",
                severity=Severity.CRITICAL,
                business_impact="b",
                seo_impact="s",
                confidence_score=1.0,
                implementation_guidance="g",
            )
        )
        session.add(
            NotificationRule(
                website_id=website.id,
                enabled=True,
                critical_issue_alert=True,
                score_drop_threshold=None,
                email_to=["ops@example.com"],
            )
        )
        await session.commit()
        scan_id = scan.id

    yield scan_id
    await engine.dispose()


@pytest.mark.asyncio
async def test_alert_dispatch_does_not_block_event_loop(monkeypatch: pytest.MonkeyPatch, alerts_db: str) -> None:
    def blocking_send(*args, **kwargs) -> SendResult:
        time.sleep(SEND_DELAY_SECONDS)
        return SendResult("sent")

    monkeypatch.setattr(SMTPEmail, "is_configured", lambda self: True)
    monkeypatch.setattr(SMTPEmail, "send", blocking_send)
    monkeypatch.setattr(SlackWebhook, "is_configured", lambda self: True)
    monkeypatch.setattr(SlackWebhook, "send", blocking_send)
    monkeypatch.setattr(DiscordWebhook, "is_configured", lambda self: True)
    monkeypatch.setattr(DiscordWebhook, "send", blocking_send)

    heartbeat_ticks = 0
    stop = False

    async def heartbeat() -> None:
        nonlocal heartbeat_ticks
        while not stop:
            heartbeat_ticks += 1
            await asyncio.sleep(0.005)

    heartbeat_task = asyncio.create_task(heartbeat())
    start = time.perf_counter()
    result = await alerts_module.evaluate_scan_alerts(alerts_db)
    elapsed = time.perf_counter() - start
    stop = True
    await heartbeat_task

    assert result["status"] == "dispatched"
    assert result["sent"] is True
    assert result["channels"] == {"email": "sent", "slack": "sent", "discord": "sent"}
    # Three blocking sends of SEND_DELAY_SECONDS each => ~150ms of blocking I/O.
    # If it were still on the event loop, the heartbeat could make almost no
    # progress during that span (0-1 ticks). Threaded, the loop stays free and
    # the heartbeat accumulates many ticks over the same wall-clock window
    # (GIL/thread scheduling jitter means the exact count varies, so use a
    # loose floor rather than a tight ratio).
    assert heartbeat_ticks >= 10, (
        f"heartbeat only ticked {heartbeat_ticks} times over {elapsed:.3f}s — event loop appears blocked"
    )
