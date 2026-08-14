"""Celery Beat schedule registration from NotificationRule rows.

On worker/beat startup, `sync_beat_schedule` reads enabled rules that have a
schedule_cron and registers a periodic task that enqueues a scheduled scan for
that website. This keeps scheduling data-driven (per website) rather than
hardcoded.
"""

from __future__ import annotations

import logging

from celery.schedules import crontab
from sqlalchemy import select

from app.core.db import AsyncSessionLocal
from app.models.notification import NotificationRule
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


def _parse_cron(expr: str) -> crontab | None:
    """Parse a 5-field cron string into a Celery crontab."""
    try:
        minute, hour, dom, month, dow = expr.split()
        return crontab(minute=minute, hour=hour, day_of_month=dom, month_of_year=month, day_of_week=dow)
    except Exception as exc:
        logger.warning("Invalid cron '%s': %s", expr, exc)
        return None


async def _load_rules() -> list[tuple[str, str]]:
    async with AsyncSessionLocal() as session:
        rows = (
            await session.execute(
                select(NotificationRule).where(
                    NotificationRule.enabled == True,  # noqa: E712
                    NotificationRule.schedule_cron.is_not(None),
                )
            )
        ).scalars().all()
        return [(str(r.website_id), r.schedule_cron) for r in rows if r.schedule_cron]


def sync_beat_schedule() -> dict:
    """Build and install the beat schedule. Returns the schedule dict (also for
    inspection/tests). Safe to call repeatedly."""
    import asyncio

    try:
        rules = asyncio.run(_load_rules())
    except Exception as exc:
        logger.warning("Could not load schedule rules (DB unavailable?): %s", exc)
        return {}

    schedule: dict = {}
    for website_id, cron_expr in rules:
        sched = _parse_cron(cron_expr)
        if sched is None:
            continue
        schedule[f"scheduled-scan-{website_id}"] = {
            "task": "app.workers.scheduled.trigger_scheduled_scan",
            "schedule": sched,
            "args": (website_id,),
        }
    celery_app.conf.beat_schedule = schedule
    logger.info("Installed %d scheduled scan(s)", len(schedule))
    return schedule


@celery_app.on_after_configure.connect
def _register_schedules(sender, **_kwargs):  # pragma: no cover - celery signal
    try:
        sync_beat_schedule()
    except Exception as exc:
        logger.warning("Beat schedule sync skipped: %s", exc)
