"""Celery application. Broker + result backend both use Redis.

Referenced by docker-compose (`celery -A app.workers.celery_app worker/beat`)
and by app.api.scans (`run_scan_job.delay(...)`).
"""

from __future__ import annotations

from celery import Celery

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "wip",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["app.workers.tasks", "app.workers.scheduled"],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=60 * 60,          # hard cap: 1h per scan
    task_soft_time_limit=55 * 60,
    worker_max_tasks_per_child=20,     # recycle workers (Playwright leaks)
    beat_schedule={},                   # populated at runtime by monitoring.scheduler
)
