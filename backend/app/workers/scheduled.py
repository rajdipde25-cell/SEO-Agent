"""Scheduled / monitoring Celery tasks.

Kept intentionally small and stable: the heavy alerting logic lives in
app.monitoring. These tasks are the Celery-facing entry points that Celery
Beat invokes. `app.monitoring.scheduler` registers the beat schedule at
worker startup from enabled NotificationRule rows.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone

from sqlalchemy import select

from app.core.db import AsyncSessionLocal
from app.core.enums import ScanStatus, ScanTrigger
from app.models.scan import Scan
from app.workers.celery_app import celery_app
from app.workers.tasks import run_scan_job

logger = logging.getLogger(__name__)


async def _create_scheduled_scan(website_id: str) -> str | None:
    async with AsyncSessionLocal() as session:
        scan = Scan(
            website_id=website_id,
            status=ScanStatus.PENDING,
            trigger=ScanTrigger.SCHEDULED,
            started_at=datetime.now(timezone.utc),
            config={},
        )
        session.add(scan)
        await session.commit()
        await session.refresh(scan)
        return str(scan.id)


@celery_app.task(name="app.workers.scheduled.trigger_scheduled_scan")
def trigger_scheduled_scan(website_id: str) -> str | None:
    """Create a SCHEDULED scan row and enqueue the normal scan job."""
    scan_id = asyncio.run(_create_scheduled_scan(website_id))
    if scan_id:
        run_scan_job.delay(website_id, scan_id)
    return scan_id


@celery_app.task(name="app.workers.scheduled.evaluate_alerts")
def evaluate_alerts(scan_id: str) -> None:
    """Evaluate notification rules against a finished scan (score drop /
    critical issues) and dispatch notifications. Implemented in
    app.monitoring.alerts; imported lazily so this module stays import-safe
    even before monitoring is fully wired."""
    try:
        from app.monitoring.alerts import evaluate_scan_alerts

        asyncio.run(evaluate_scan_alerts(scan_id))
    except Exception as exc:  # never let alerting failure crash the worker
        logger.warning("Alert evaluation skipped for scan %s: %s", scan_id, exc)
