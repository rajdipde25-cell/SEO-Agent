# Orchestrator Execution Context

> 35 nodes · cohesion 0.10

## Key Concepts

- **ScanContext** (31 connections) — `backend/app/audits/base.py`
- **page_url()** (15 connections) — `backend/app/audits/common.py`
- **dedup_cap()** (13 connections) — `backend/app/audits/common.py`
- **is_html_page()** (8 connections) — `backend/app/audits/common.py`
- **.run()** (8 connections) — `backend/app/audits/plugins/social_preview.py`
- **.run()** (8 connections) — `backend/app/audits/schema_validation/schema_validation.py`
- **.run()** (8 connections) — `backend/app/audits/security/security.py`
- **.run()** (7 connections) — `backend/app/audits/mobile/mobile_usability.py`
- **.run()** (7 connections) — `backend/app/audits/performance/performance.py`
- **.run()** (7 connections) — `backend/app/audits/plugins/international_seo.py`
- **.run()** (6 connections) — `backend/app/audits/accessibility/accessibility.py`
- **.run()** (6 connections) — `backend/app/audits/cwv/core_web_vitals.py`
- **.run()** (6 connections) — `backend/app/audits/plugins/crawl_budget.py`
- **.run()** (6 connections) — `backend/app/audits/plugins/image_seo.py`
- **common.py** (5 connections) — `backend/app/audits/common.py`
- **header_get()** (4 connections) — `backend/app/audits/common.py`
- **SocialPreviewPlugin** (4 connections) — `backend/app/audits/plugins/social_preview.py`
- **social_preview.py** (3 connections) — `backend/app/audits/plugins/social_preview.py`
- **_extract_meta()** (2 connections) — `backend/app/audits/plugins/social_preview.py`
- **Issue** (1 connections)
- **Everything a plugin needs to run, assembled by the orchestrator before     any p** (1 connections) — `backend/app/audits/base.py`
- **Any** (1 connections)
- **Small shared helpers for audit plugins. Contains NO plugins itself (safe for Plu** (1 connections) — `backend/app/audits/common.py`
- **De-duplicate preserving order and cap the list. Returns (urls, truncated).** (1 connections) — `backend/app/audits/common.py`
- **True for real HTML documents worth auditing (2xx, has body/text).** (1 connections) — `backend/app/audits/common.py`
- *... and 10 more nodes in this community*

## Relationships

- [Audit Plugins Base](Audit_Plugins_Base.md) (13 shared connections)
- [Module: Raw proof for a single Issue. Keep this concrete and inspectable —     a reviewe](Module-_Raw_proof_for_a_single_Issue._Keep_this_concrete_and_inspectable_%E2%80%94_____a_reviewe.md) (11 shared connections)
- [Module: local_seo.py](Module-_local_seo.py.md) (4 shared connections)
- [Module: js_rendering.py](Module-_js_rendering.py.md) (3 shared connections)
- [Module: competitor_benchmark.py](Module-_competitor_benchmark.py.md) (2 shared connections)
- [Module: eeat.py](Module-_eeat.py.md) (2 shared connections)
- [Module: search_essentials.py](Module-_search_essentials.py.md) (2 shared connections)
- [Module: technical_seo.py](Module-_technical_seo.py.md) (2 shared connections)
- [Audit Discovery & Settings](Audit_Discovery_%26_Settings.md) (2 shared connections)
- [Module: types.py](Module-_types.py.md) (2 shared connections)
- [AI Gateway Orchestrator](AI_Gateway_Orchestrator.md) (1 shared connections)
- [Module: content_quality.py](Module-_content_quality.py.md) (1 shared connections)

## Source Files

- `backend/app/audits/accessibility/accessibility.py`
- `backend/app/audits/base.py`
- `backend/app/audits/common.py`
- `backend/app/audits/cwv/core_web_vitals.py`
- `backend/app/audits/mobile/mobile_usability.py`
- `backend/app/audits/performance/performance.py`
- `backend/app/audits/plugins/crawl_budget.py`
- `backend/app/audits/plugins/image_seo.py`
- `backend/app/audits/plugins/international_seo.py`
- `backend/app/audits/plugins/social_preview.py`
- `backend/app/audits/schema_validation/schema_validation.py`
- `backend/app/audits/security/security.py`

## Audit Trail

- EXTRACTED: 99 (58%)
- INFERRED: 71 (42%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*