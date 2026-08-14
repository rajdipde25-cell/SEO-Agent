# Module: notifications.py

> 13 nodes · cohesion 0.27

## Key Concepts

- **NotificationRule** (15 connections) — `backend/app/models/notification.py`
- **notifications.py** (7 connections) — `backend/app/api/notifications.py`
- **list_notification_logs()** (7 connections) — `backend/app/api/notifications.py`
- **create_rule()** (6 connections) — `backend/app/api/notifications.py`
- **update_rule()** (6 connections) — `backend/app/api/notifications.py`
- **delete_rule()** (5 connections) — `backend/app/api/notifications.py`
- **list_rules_for_website()** (5 connections) — `backend/app/api/notifications.py`
- **AsyncSession** (5 connections)
- **NotificationRuleCreate** (5 connections) — `backend/app/schemas/notification.py`
- **notification.py** (3 connections) — `backend/app/models/notification.py`
- **Notifications Router: CRUD operations for alert rules and history logs.** (1 connections) — `backend/app/api/notifications.py`
- **Monitoring: scheduled scans, score-drop / critical-issue alert rules, and the lo** (1 connections) — `backend/app/models/notification.py`
- **BaseModel** (1 connections)

## Relationships

- [API Routers: Issues & Users](API_Routers-_Issues_%26_Users.md) (7 shared connections)
- [Module: websites.py](Module-_websites.py.md) (6 shared connections)
- [Database Schemas](Database_Schemas.md) (6 shared connections)
- [Core Enums & Types](Core_Enums_%26_Types.md) (2 shared connections)
- [Module: main.py](Module-_main.py.md) (1 shared connections)
- [Module: offset parameters.](Module-_offset_parameters.md) (1 shared connections)
- [Module: alerts.py](Module-_alerts.py.md) (1 shared connections)
- [Module: scheduler.py](Module-_scheduler.py.md) (1 shared connections)

## Source Files

- `backend/app/api/notifications.py`
- `backend/app/models/notification.py`
- `backend/app/schemas/notification.py`

## Audit Trail

- EXTRACTED: 38 (57%)
- INFERRED: 29 (43%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*