# Module: Deterministic render sampling — same URL always gets the same decision.      R

> 16 nodes · cohesion 0.12

## Key Concepts

- **TestRenderSampling** (12 connections) — `backend/tests/test_phase2.py`
- **_should_render()** (4 connections) — `backend/app/crawler/discovery.py`
- **.import_helper()** (2 connections) — `backend/tests/test_phase2.py`
- **.test_crawl_config_has_render_sample_rate()** (2 connections) — `backend/tests/test_phase2.py`
- **.test_depth_0_always_rendered()** (2 connections) — `backend/tests/test_phase2.py`
- **.test_deterministic_same_url_same_result()** (2 connections) — `backend/tests/test_phase2.py`
- **.test_different_urls_can_differ()** (2 connections) — `backend/tests/test_phase2.py`
- **.test_sitemap_page_always_rendered()** (2 connections) — `backend/tests/test_phase2.py`
- **Deterministic render sampling — same URL always gets the same decision.      R** (1 connections) — `backend/app/crawler/discovery.py`
- **_should_render determinism and boundary conditions.** (1 connections) — `backend/tests/test_phase2.py`
- **Root page must always be rendered regardless of sample_rate.** (1 connections) — `backend/tests/test_phase2.py`
- **Sitemap-seeded pages must always be rendered.** (1 connections) — `backend/tests/test_phase2.py`
- **Same URL must always get the same render decision.** (1 connections) — `backend/tests/test_phase2.py`
- **At 50% sample rate, different URLs should not all resolve identically.** (1 connections) — `backend/tests/test_phase2.py`
- **.test_rate_0_always_false_for_inner_pages()** (1 connections) — `backend/tests/test_phase2.py`
- **.test_rate_1_always_true()** (1 connections) — `backend/tests/test_phase2.py`

## Relationships

- [Module: discovery.py](Module-_discovery.py.md) (2 shared connections)
- [Module: types.py](Module-_types.py.md) (2 shared connections)
- [Core Enums & Types](Core_Enums_%26_Types.md) (1 shared connections)
- [Module: test_phase2.py](Module-_test_phase2.py.md) (1 shared connections)

## Source Files

- `backend/app/crawler/discovery.py`
- `backend/tests/test_phase2.py`

## Audit Trail

- EXTRACTED: 31 (86%)
- INFERRED: 5 (14%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*