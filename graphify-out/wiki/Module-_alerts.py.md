# Module: alerts.py

> 13 nodes · cohesion 0.21

## Key Concepts

- **evaluate_scan_alerts()** (11 connections) — `backend/app/monitoring/alerts.py`
- **_persist()** (11 connections) — `backend/app/workers/tasks.py`
- **_execute_scan()** (9 connections) — `backend/app/workers/tasks.py`
- **tasks.py** (5 connections) — `backend/app/workers/tasks.py`
- **alerts.py** (3 connections) — `backend/app/monitoring/alerts.py`
- **_overall_health()** (3 connections) — `backend/app/monitoring/alerts.py`
- **_evidence_to_dicts()** (2 connections) — `backend/app/workers/tasks.py`
- **run_scan_job()** (2 connections) — `backend/app/workers/tasks.py`
- **Alert evaluation: after a scan completes, compare it against the previous scan a** (1 connections) — `backend/app/monitoring/alerts.py`
- **Evaluate + dispatch. Returns a summary dict (also useful for tests).** (1 connections) — `backend/app/monitoring/alerts.py`
- **Website** (1 connections)
- **Celery task that runs a scan end-to-end and persists it.  Contract (frozen, ca** (1 connections) — `backend/app/workers/tasks.py`
- **Scan** (1 connections)

## Relationships

- [Database Schemas](Database_Schemas.md) (5 shared connections)
- [Module: notifications.py](Module-_notifications.py.md) (4 shared connections)
- [API Routers: Issues & Users](API_Routers-_Issues_%26_Users.md) (4 shared connections)
- [Audit Discovery & Settings](Audit_Discovery_%26_Settings.md) (4 shared connections)
- [Module: scheduled.py](Module-_scheduled.py.md) (1 shared connections)
- [Module: poem.py](Module-_poem.py.md) (1 shared connections)

## Source Files

- `backend/app/monitoring/alerts.py`
- `backend/app/workers/tasks.py`

## Audit Trail

- EXTRACTED: 31 (61%)
- INFERRED: 20 (39%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*