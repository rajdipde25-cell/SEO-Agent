# Database Schemas

> 37 nodes · cohesion 0.14

## Key Concepts

- **Base** (27 connections) — `backend/app/models/base.py`
- **UUIDPKMixin** (26 connections) — `backend/app/models/base.py`
- **TimestampMixin** (21 connections) — `backend/app/models/base.py`
- **CompetitorSite** (17 connections) — `backend/app/models/hierarchy.py`
- **CategoryScore** (15 connections) — `backend/app/models/issue.py`
- **PageNodeOut** (14 connections) — `backend/app/api/scans.py`
- **Config** (13 connections) — `backend/app/api/scans.py`
- **Issue** (13 connections) — `backend/app/models/issue.py`
- **KeywordPositionHistory** (12 connections) — `backend/app/models/analytics.py`
- **ActionPlanItem** (12 connections) — `backend/app/models/issue.py`
- **Page** (12 connections) — `backend/app/models/scan.py`
- **DomainMetric** (11 connections) — `backend/app/models/analytics.py`
- **IssueStatus** (10 connections) — `backend/app/core/enums.py`
- **KeywordRanking** (10 connections) — `backend/app/models/analytics.py`
- **EvidenceArtifact** (10 connections) — `backend/app/models/issue.py`
- **BacklinkRecord** (9 connections) — `backend/app/models/analytics.py`
- **IssueStatusHistory** (8 connections) — `backend/app/models/issue.py`
- **PatchProposal** (8 connections) — `backend/app/models/prompt_patch.py`
- **PromptTemplate** (8 connections) — `backend/app/models/prompt_patch.py`
- **base.py** (6 connections) — `backend/app/models/base.py`
- **issue.py** (6 connections) — `backend/app/models/issue.py`
- **NotificationLog** (6 connections) — `backend/app/models/notification.py`
- **PatchGeneratedBy** (5 connections) — `backend/app/core/enums.py`
- **analytics.py** (5 connections) — `backend/app/models/analytics.py`
- **PatchStatus** (4 connections) — `backend/app/core/enums.py`
- *... and 12 more nodes in this community*

## Relationships

- [API Routers: Issues & Users](API_Routers-_Issues_%26_Users.md) (30 shared connections)
- [Core Enums & Types](Core_Enums_%26_Types.md) (16 shared connections)
- [Module: websites.py](Module-_websites.py.md) (13 shared connections)
- [Module: auth.py](Module-_auth.py.md) (12 shared connections)
- [Audit Plugins Base](Audit_Plugins_Base.md) (8 shared connections)
- [Module: analytics.py](Module-_analytics.py.md) (7 shared connections)
- [Module: poem.py](Module-_poem.py.md) (6 shared connections)
- [Module: notifications.py](Module-_notifications.py.md) (6 shared connections)
- [Audit Discovery & Settings](Audit_Discovery_%26_Settings.md) (5 shared connections)
- [Module: alerts.py](Module-_alerts.py.md) (5 shared connections)
- [Module: test_native_seo.py](Module-_test_native_seo.py.md) (4 shared connections)
- [AI Gateway Orchestrator](AI_Gateway_Orchestrator.md) (3 shared connections)

## Source Files

- `backend/app/api/scans.py`
- `backend/app/core/enums.py`
- `backend/app/models/analytics.py`
- `backend/app/models/base.py`
- `backend/app/models/hierarchy.py`
- `backend/app/models/issue.py`
- `backend/app/models/notification.py`
- `backend/app/models/prompt_patch.py`
- `backend/app/models/scan.py`

## Audit Trail

- EXTRACTED: 171 (56%)
- INFERRED: 133 (44%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*