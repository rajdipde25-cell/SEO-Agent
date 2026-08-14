# Audit Plugins Base

> 45 nodes · cohesion 0.06

## Key Concepts

- **Severity** (42 connections) — `backend/app/core/enums.py`
- **AuditPlugin** (30 connections) — `backend/app/audits/base.py`
- **PluginRegistry** (8 connections) — `backend/app/audits/base.py`
- **base.py** (7 connections) — `backend/app/audits/base.py`
- **IssueStatusUpdate** (6 connections) — `backend/app/schemas/issue.py`
- **Issue** (5 connections) — `backend/app/audits/base.py`
- **EvidenceOut** (5 connections) — `backend/app/schemas/issue.py`
- **AccessibilityPlugin** (4 connections) — `backend/app/audits/accessibility/accessibility.py`
- **.run()** (4 connections) — `backend/app/audits/base.py`
- **register_plugin()** (4 connections) — `backend/app/audits/base.py`
- **CoreWebVitalsPlugin** (4 connections) — `backend/app/audits/cwv/core_web_vitals.py`
- **MobileUsabilityPlugin** (4 connections) — `backend/app/audits/mobile/mobile_usability.py`
- **PerformancePlugin** (4 connections) — `backend/app/audits/performance/performance.py`
- **CrawlBudgetPlugin** (4 connections) — `backend/app/audits/plugins/crawl_budget.py`
- **ImageSeoPlugin** (4 connections) — `backend/app/audits/plugins/image_seo.py`
- **InternationalSeoPlugin** (4 connections) — `backend/app/audits/plugins/international_seo.py`
- **SecurityPlugin** (4 connections) — `backend/app/audits/security/security.py`
- **IssueOut** (4 connections) — `backend/app/schemas/issue.py`
- **.register()** (3 connections) — `backend/app/audits/base.py`
- **issue.py** (3 connections) — `backend/app/schemas/issue.py`
- **accessibility.py** (2 connections) — `backend/app/audits/accessibility/accessibility.py`
- **.all()** (2 connections) — `backend/app/audits/base.py`
- **.get()** (2 connections) — `backend/app/audits/base.py`
- **core_web_vitals.py** (2 connections) — `backend/app/audits/cwv/core_web_vitals.py`
- **mobile_usability.py** (2 connections) — `backend/app/audits/mobile/mobile_usability.py`
- *... and 20 more nodes in this community*

## Relationships

- [Orchestrator Execution Context](Orchestrator_Execution_Context.md) (13 shared connections)
- [Database Schemas](Database_Schemas.md) (8 shared connections)
- [Core Enums & Types](Core_Enums_%26_Types.md) (5 shared connections)
- [Module: Raw proof for a single Issue. Keep this concrete and inspectable —     a reviewe](Module-_Raw_proof_for_a_single_Issue._Keep_this_concrete_and_inspectable_%E2%80%94_____a_reviewe.md) (4 shared connections)
- [Module: local_seo.py](Module-_local_seo.py.md) (4 shared connections)
- [AI Gateway Orchestrator](AI_Gateway_Orchestrator.md) (3 shared connections)
- [Module: scoring.py](Module-_scoring.py.md) (3 shared connections)
- [Module: competitor_benchmark.py](Module-_competitor_benchmark.py.md) (2 shared connections)
- [Module: content_quality.py](Module-_content_quality.py.md) (2 shared connections)
- [Module: eeat.py](Module-_eeat.py.md) (2 shared connections)
- [Module: geo_ai_search.py](Module-_geo_ai_search.py.md) (2 shared connections)
- [Module: onpage_seo.py](Module-_onpage_seo.py.md) (2 shared connections)

## Source Files

- `backend/app/audits/accessibility/accessibility.py`
- `backend/app/audits/base.py`
- `backend/app/audits/cwv/core_web_vitals.py`
- `backend/app/audits/mobile/mobile_usability.py`
- `backend/app/audits/performance/performance.py`
- `backend/app/audits/plugins/crawl_budget.py`
- `backend/app/audits/plugins/image_seo.py`
- `backend/app/audits/plugins/international_seo.py`
- `backend/app/audits/security/security.py`
- `backend/app/core/enums.py`
- `backend/app/schemas/issue.py`

## Audit Trail

- EXTRACTED: 127 (67%)
- INFERRED: 62 (33%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*