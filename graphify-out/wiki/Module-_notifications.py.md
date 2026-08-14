# Module: notifications.py

> 18 nodes · cohesion 0.18

## Key Concepts

- **DiscordWebhook** (7 connections) — `backend/app/integrations/notifications.py`
- **SlackWebhook** (7 connections) — `backend/app/integrations/notifications.py`
- **SMTPEmail** (6 connections) — `backend/app/integrations/notifications.py`
- **notifications.py** (5 connections) — `backend/app/integrations/notifications.py`
- **._webhook()** (5 connections) — `backend/app/integrations/notifications.py`
- **test_alert_dispatch_does_not_block_event_loop()** (5 connections) — `backend/tests/test_notifications_async.py`
- **SendResult** (4 connections) — `backend/app/integrations/notifications.py`
- **.is_configured()** (3 connections) — `backend/app/integrations/notifications.py`
- **.send()** (3 connections) — `backend/app/integrations/notifications.py`
- **.send()** (3 connections) — `backend/app/integrations/notifications.py`
- **.send()** (3 connections) — `backend/app/integrations/notifications.py`
- **test_notifications_async.py** (3 connections) — `backend/tests/test_notifications_async.py`
- **.is_configured()** (2 connections) — `backend/app/integrations/notifications.py`
- **MonkeyPatch** (2 connections)
- **Notification integrations: SMTP email, Slack webhook, Discord webhook.  Used by** (1 connections) — `backend/app/integrations/notifications.py`
- **._webhook()** (1 connections) — `backend/app/integrations/notifications.py`
- **.is_configured()** (1 connections) — `backend/app/integrations/notifications.py`
- **Regression test for the event-loop-blocking fix in `evaluate_scan_alerts`.  Befo** (1 connections) — `backend/tests/test_notifications_async.py`

## Relationships

- [Module: base.py](Module-_base.py.md) (3 shared connections)
- [Module: alerts.py](Module-_alerts.py.md) (3 shared connections)
- [API Routers: Issues & Users](API_Routers-_Issues_%26_Users.md) (2 shared connections)

## Source Files

- `backend/app/integrations/notifications.py`
- `backend/tests/test_notifications_async.py`

## Audit Trail

- EXTRACTED: 53 (85%)
- INFERRED: 9 (15%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*