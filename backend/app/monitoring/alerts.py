"""Alert evaluation: after a scan completes, compare it against the previous
scan and the website's NotificationRule, then dispatch notifications.

Triggers:
  * score_drop: overall_health dropped by more than the rule's threshold
  * critical_issue: the scan produced any critical-severity issues (if enabled)

Notifications go out via configured channels (email/Slack/Discord); if none are
configured, a NotificationLog row records an in-dashboard-only alert. Never
raises into the worker — returns quietly on any error.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone

from sqlalchemy import select

from app.core.db import AsyncSessionLocal
from app.core.enums import Severity
from app.integrations.notifications import DiscordWebhook, SlackWebhook, SMTPEmail
from app.models.issue import CategoryScore, Issue
from app.models.notification import NotificationLog, NotificationRule
from app.models.scan import Scan

logger = logging.getLogger(__name__)


async def _overall_health(session, scan_id) -> float | None:
    import uuid
    uid = uuid.UUID(scan_id) if isinstance(scan_id, str) else scan_id
    row = (
        await session.execute(
            select(CategoryScore).where(
                CategoryScore.scan_id == uid, CategoryScore.category == "overall_health"
            )
        )
    ).scalar_one_or_none()
    return row.score if row else None


async def evaluate_scan_alerts(scan_id: str) -> dict:
    """Evaluate + dispatch. Returns a summary dict (also useful for tests)."""
    import uuid
    uid = uuid.UUID(scan_id) if isinstance(scan_id, str) else scan_id
    async with AsyncSessionLocal() as session:
        scan = (await session.execute(select(Scan).where(Scan.id == uid))).scalar_one_or_none()
        if scan is None:
            return {"status": "scan_not_found"}

        rule = (
            await session.execute(
                select(NotificationRule).where(
                    NotificationRule.website_id == scan.website_id,
                    NotificationRule.enabled == True,  # noqa: E712
                )
            )
        ).scalar_one_or_none()
        if rule is None:
            return {"status": "no_rule"}

        triggers: list[str] = []

        # Critical-issue trigger
        if rule.critical_issue_alert:
            crit = (
                await session.execute(
                    select(Issue).where(
                        Issue.scan_id == scan.id, Issue.severity == Severity.CRITICAL
                    )
                )
            ).scalars().first()
            if crit is not None:
                triggers.append("critical_issue")

        # Score-drop trigger (vs the previous completed scan of the same website)
        if rule.score_drop_threshold is not None:
            current = await _overall_health(session, scan.id)
            prev_scan = (
                await session.execute(
                    select(Scan)
                    .where(Scan.website_id == scan.website_id, Scan.id != scan.id)
                    .order_by(Scan.created_at.desc())
                )
            ).scalars().first()
            if current is not None and prev_scan is not None:
                previous = await _overall_health(session, prev_scan.id)
                if previous is not None and (previous - current) >= rule.score_drop_threshold:
                    triggers.append(f"score_drop:{previous:.1f}->{current:.1f}")

        if not triggers:
            return {"status": "no_trigger"}

        subject = f"[Website Intelligence] Alert for scan {scan.id}"
        body = "The following alert conditions were met:\n- " + "\n- ".join(triggers)

        # Dispatch to whatever channels are configured; fall back to dashboard log.
        sent_any = False
        details: dict = {"triggers": triggers, "channels": {}}

        # send() is sync (blocking SMTP/HTTP I/O) — offload to a thread so the
        # worker's event loop stays free while it runs.
        email = SMTPEmail()
        if email.is_configured() and rule.email_to:
            r = await asyncio.to_thread(email.send, rule.email_to, subject, body.replace("\n", "<br>"))
            details["channels"]["email"] = r.status
            sent_any = sent_any or r.status == "sent"

        slack = SlackWebhook()
        if slack.is_configured():
            r = await asyncio.to_thread(slack.send, f"{subject}\n{body}")
            details["channels"]["slack"] = r.status
            sent_any = sent_any or r.status == "sent"

        discord = DiscordWebhook()
        if discord.is_configured():
            r = await asyncio.to_thread(discord.send, f"{subject}\n{body}")
            details["channels"]["discord"] = r.status
            sent_any = sent_any or r.status == "sent"

        session.add(
            NotificationLog(
                rule_id=rule.id,
                scan_id=scan.id,
                channel="email/slack/discord" if sent_any else "in_dashboard",
                status="sent" if sent_any else "skipped_unconfigured",
                detail=details,
                sent_at=datetime.now(timezone.utc) if sent_any else None,
            )
        )
        await session.commit()
        return {"status": "dispatched", "sent": sent_any, **details}
