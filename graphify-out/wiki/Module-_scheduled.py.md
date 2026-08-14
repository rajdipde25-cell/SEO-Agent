# Module: scheduled.py

> 7 nodes · cohesion 0.33

## Key Concepts

- **scheduled.py** (4 connections) — `backend/app/workers/scheduled.py`
- **_create_scheduled_scan()** (3 connections) — `backend/app/workers/scheduled.py`
- **evaluate_alerts()** (3 connections) — `backend/app/workers/scheduled.py`
- **trigger_scheduled_scan()** (3 connections) — `backend/app/workers/scheduled.py`
- **Scheduled / monitoring Celery tasks.  Kept intentionally small and stable: the h** (1 connections) — `backend/app/workers/scheduled.py`
- **Create a SCHEDULED scan row and enqueue the normal scan job.** (1 connections) — `backend/app/workers/scheduled.py`
- **Evaluate notification rules against a finished scan (score drop /     critical i** (1 connections) — `backend/app/workers/scheduled.py`

## Relationships

- [API Routers: Issues & Users](API_Routers-_Issues_%26_Users.md) (1 shared connections)
- [Module: alerts.py](Module-_alerts.py.md) (1 shared connections)

## Source Files

- `backend/app/workers/scheduled.py`

## Audit Trail

- EXTRACTED: 14 (88%)
- INFERRED: 2 (12%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*