# Module: discovery.py

> 22 nodes · cohesion 0.17

## Key Concepts

- **discovery.py** (22 connections) — `backend/app/crawler/discovery.py`
- **run_crawl()** (15 connections) — `backend/app/crawler/discovery.py`
- **_process_page()** (10 connections) — `backend/app/crawler/discovery.py`
- **_extract_from_soup()** (7 connections) — `backend/app/crawler/discovery.py`
- **BeautifulSoup** (7 connections)
- **_compute_link_graph_metrics()** (5 connections) — `backend/app/crawler/discovery.py`
- **_parse_page_html()** (5 connections) — `backend/app/crawler/discovery.py`
- **_same_registered_domain()** (4 connections) — `backend/app/crawler/discovery.py`
- **_extract_structured_data()** (3 connections) — `backend/app/crawler/discovery.py`
- **_extract_visible_text()** (3 connections) — `backend/app/crawler/discovery.py`
- **_get_meta_content()** (3 connections) — `backend/app/crawler/discovery.py`
- **_registered_domain()** (3 connections) — `backend/app/crawler/discovery.py`
- **_extract_security_headers()** (2 connections) — `backend/app/crawler/discovery.py`
- **_looks_like_html()** (2 connections) — `backend/app/crawler/discovery.py`
- **_normalize_url()** (2 connections) — `backend/app/crawler/discovery.py`
- **_origin()** (2 connections) — `backend/app/crawler/discovery.py`
- **_has_skippable_extension()** (1 connections) — `backend/app/crawler/discovery.py`
- **Crawl orchestration: BFS discovery, sitemap seeding, robots filtering, raw + re** (1 connections) — `backend/app/crawler/discovery.py`
- **Run a full crawl starting at `config.root_url` and return every     successfull** (1 connections) — `backend/app/crawler/discovery.py`
- **Synchronous, CPU-bound entry point (BeautifulSoup parse + extruct     extractio** (1 connections) — `backend/app/crawler/discovery.py`
- **Populate `is_orphan`, `in_degree`, `out_degree` across the final set     of cra** (1 connections) — `backend/app/crawler/discovery.py`
- **Populate `is_orphan`, `in_degree`, `out_degree` across the final set     of cra** (1 connections) — `backend/app/crawler/discovery.py`

## Relationships

- [Module: types.py](Module-_types.py.md) (13 shared connections)
- [Module: Deterministic render sampling — same URL always gets the same decision.      R](Module-_Deterministic_render_sampling_%E2%80%94_same_URL_always_gets_the_same_decision.______R.md) (2 shared connections)
- [Module: fetcher.py](Module-_fetcher.py.md) (2 shared connections)
- [Module: renderer.py](Module-_renderer.py.md) (1 shared connections)
- [Module: robots.py](Module-_robots.py.md) (1 shared connections)
- [Module: sitemap.py](Module-_sitemap.py.md) (1 shared connections)
- [Audit Discovery & Settings](Audit_Discovery_%26_Settings.md) (1 shared connections)
- [Module: search_essentials.py](Module-_search_essentials.py.md) (1 shared connections)
- [POEM Entry Builder](POEM_Entry_Builder.md) (1 shared connections)

## Source Files

- `backend/app/crawler/discovery.py`

## Audit Trail

- EXTRACTED: 93 (92%)
- INFERRED: 8 (8%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*