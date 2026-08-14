# Module: test_native_seo.py

> 13 nodes · cohesion 0.24

## Key Concepts

- **test_native_seo.py** (10 connections) — `backend/tests/test_native_seo.py`
- **_make_website()** (8 connections) — `backend/tests/test_native_seo.py`
- **MonkeyPatch** (5 connections)
- **test_fetch_domain_overview_inserts_new_snapshot_each_call()** (4 connections) — `backend/tests/test_native_seo.py`
- **test_fetch_keyword_rankings_also_records_position_history()** (4 connections) — `backend/tests/test_native_seo.py`
- **test_fetch_returns_empty_when_not_configured()** (4 connections) — `backend/tests/test_native_seo.py`
- **test_fetch_backlink_gap_classifies_each_domain()** (3 connections) — `backend/tests/test_native_seo.py`
- **test_fetch_keyword_gap_classifies_each_keyword()** (3 connections) — `backend/tests/test_native_seo.py`
- **test_fetch_keyword_rankings_upserts_in_place()** (3 connections) — `backend/tests/test_native_seo.py`
- **test_fetch_onpage_check_shapes_response()** (3 connections) — `backend/tests/test_native_seo.py`
- **Native SEO analytics: verifies fetch_* upsert-in-place (no duplicate rows on a s** (1 connections) — `backend/tests/test_native_seo.py`
- **Unlike KeywordRanking (upserted in place), KeywordPositionHistory     accumulate** (1 connections) — `backend/tests/test_native_seo.py`
- **DomainMetric is a history table: every successful fetch inserts a new     snapsh** (1 connections) — `backend/tests/test_native_seo.py`

## Relationships

- [Module: .is_configured()](Module-_.is_configured%28%29.md) (5 shared connections)
- [Database Schemas](Database_Schemas.md) (4 shared connections)
- [Module: websites.py](Module-_websites.py.md) (1 shared connections)
- [API Routers: Issues & Users](API_Routers-_Issues_%26_Users.md) (1 shared connections)
- [Module: auth.py](Module-_auth.py.md) (1 shared connections)

## Source Files

- `backend/tests/test_native_seo.py`

## Audit Trail

- EXTRACTED: 40 (80%)
- INFERRED: 10 (20%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*