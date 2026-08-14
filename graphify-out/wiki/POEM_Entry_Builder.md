# POEM Entry Builder

> 54 nodes · cohesion 0.07

## Key Concepts

- **poem_researcher.py** (16 connections) — `backend/app/integrations/poem_researcher.py`
- **test_poem_researcher.py** (15 connections) — `backend/tests/test_poem_researcher.py`
- **build_earned_entries()** (12 connections) — `backend/app/integrations/poem_researcher.py`
- **_fetch_web()** (11 connections) — `backend/app/integrations/poem_researcher.py`
- **POEMEntryDraft** (10 connections) — `backend/app/engine/poem_builder.py`
- **_make_settings()** (10 connections) — `backend/tests/test_poem_researcher.py`
- **AsyncClient** (8 connections)
- **_structure_with_llm()** (8 connections) — `backend/app/integrations/poem_researcher.py`
- **_settings_obj()** (7 connections) — `backend/app/integrations/poem_researcher.py`
- **_fetch_duckduckgo()** (6 connections) — `backend/app/integrations/poem_researcher.py`
- **_fetch_reddit()** (6 connections) — `backend/app/integrations/poem_researcher.py`
- **_fetch_youtube()** (6 connections) — `backend/app/integrations/poem_researcher.py`
- **_compute_defaults()** (5 connections) — `backend/app/integrations/poem_researcher.py`
- **_enrich_web_results_with_jina()** (5 connections) — `backend/app/integrations/poem_researcher.py`
- **_fetch_exa()** (5 connections) — `backend/app/integrations/poem_researcher.py`
- **_fetch_searxng()** (5 connections) — `backend/app/integrations/poem_researcher.py`
- **_build_earned_entries_safe()** (4 connections) — `backend/app/engine/orchestrator.py`
- **poem_builder.py** (4 connections) — `backend/app/engine/poem_builder.py`
- **build_owned_entries()** (4 connections) — `backend/app/engine/poem_builder.py`
- **_extract_brand()** (4 connections) — `backend/app/integrations/poem_researcher.py`
- **_fetch_tavily()** (4 connections) — `backend/app/integrations/poem_researcher.py`
- **_scrape_page_with_jina()** (4 connections) — `backend/app/integrations/poem_researcher.py`
- **_unwrap_duckduckgo_redirect()** (3 connections) — `backend/app/integrations/poem_researcher.py`
- **test_build_earned_entries_aggregates_sources()** (3 connections) — `backend/tests/test_poem_researcher.py`
- **test_fetch_reddit_returns_results()** (3 connections) — `backend/tests/test_poem_researcher.py`
- *... and 29 more nodes in this community*

## Relationships

- [Audit Discovery & Settings](Audit_Discovery_%26_Settings.md) (5 shared connections)
- [Core Enums & Types](Core_Enums_%26_Types.md) (2 shared connections)
- [Module: discovery.py](Module-_discovery.py.md) (1 shared connections)
- [LLM Providers Base](LLM_Providers_Base.md) (1 shared connections)
- [Module: geo_strategy_agent.py](Module-_geo_strategy_agent.py.md) (1 shared connections)
- [Module: mcp_client.py](Module-_mcp_client.py.md) (1 shared connections)

## Source Files

- `backend/app/engine/orchestrator.py`
- `backend/app/engine/poem_builder.py`
- `backend/app/integrations/poem_researcher.py`
- `backend/tests/test_poem_researcher.py`

## Audit Trail

- EXTRACTED: 177 (82%)
- INFERRED: 40 (18%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*