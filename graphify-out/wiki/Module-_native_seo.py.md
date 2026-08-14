# Module: native_seo.py

> 20 nodes · cohesion 0.17

## Key Concepts

- **native_seo.py** (10 connections) — `backend/app/native_seo.py`
- **fetch_keyword_rankings()** (10 connections) — `backend/app/native_seo.py`
- **fetch_backlinks()** (8 connections) — `backend/app/native_seo.py`
- **fetch_domain_overview()** (8 connections) — `backend/app/native_seo.py`
- **_task_result()** (8 connections) — `backend/app/native_seo.py`
- **_domain()** (6 connections) — `backend/app/native_seo.py`
- **fetch_backlink_gap()** (6 connections) — `backend/app/native_seo.py`
- **fetch_keyword_gap()** (6 connections) — `backend/app/native_seo.py`
- **fetch_onpage_check()** (5 connections) — `backend/app/native_seo.py`
- **AsyncSession** (3 connections)
- **Native SEO analytics service: pulls domain overview, keyword rankings, and backl** (1 connections) — `backend/app/native_seo.py`
- **Live keyword-gap comparison against a competitor domain (SEMrush's     "Keyword** (1 connections) — `backend/app/native_seo.py`
- **Live backlink-gap comparison against a competitor domain (SEMrush's     "Backlin** (1 connections) — `backend/app/native_seo.py`
- **Live single-URL on-page audit (SEMrush's "On Page SEO Checker" tool).     Not pe** (1 connections) — `backend/app/native_seo.py`
- **DataForSEO wraps every response as tasks[0].result[0].** (1 connections) — `backend/app/native_seo.py`
- **Insert a new DomainMetric snapshot row (never overwrite in place) so     /analyt** (1 connections) — `backend/app/native_seo.py`
- **Upserts the "current" KeywordRanking row per keyword, and alongside it     inser** (1 connections) — `backend/app/native_seo.py`
- **BacklinkRecord** (1 connections)
- **DomainMetric** (1 connections)
- **KeywordRanking** (1 connections)

## Relationships

- [Module: analytics.py](Module-_analytics.py.md) (7 shared connections)
- [Module: .is_configured()](Module-_.is_configured%28%29.md) (6 shared connections)
- [Database Schemas](Database_Schemas.md) (3 shared connections)

## Source Files

- `backend/app/native_seo.py`

## Audit Trail

- EXTRACTED: 65 (81%)
- INFERRED: 15 (19%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*