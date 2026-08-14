# Module: .from_dict()

> 23 nodes · cohesion 0.13

## Key Concepts

- **AIProviderConfig** (17 connections) — `backend/app/models/ai.py`
- **get_client_class()** (9 connections) — `backend/app/ai/providers/registry.py`
- **get_provider()** (9 connections) — `backend/app/ai/providers/registry.py`
- **providers.py** (8 connections) — `backend/app/api/providers.py`
- **update_provider()** (6 connections) — `backend/app/api/providers.py`
- **create_provider()** (5 connections) — `backend/app/api/providers.py`
- **AsyncSession** (5 connections)
- **test_provider_health()** (5 connections) — `backend/app/api/providers.py`
- **registry.py** (4 connections) — `backend/app/ai/providers/registry.py`
- **invalidate_provider()** (4 connections) — `backend/app/ai/providers/registry.py`
- **delete_provider()** (4 connections) — `backend/app/api/providers.py`
- **ai.py** (4 connections) — `backend/app/models/ai.py`
- **list_providers()** (3 connections) — `backend/app/api/providers.py`
- **.from_dict()** (2 connections) — `backend/app/ai/providers/capabilities.py`
- **probe_provider()** (2 connections) — `backend/app/api/providers.py`
- **Any** (1 connections)
- **Registry for dynamic resolution and instantiation of AI providers.** (1 connections) — `backend/app/ai/providers/registry.py`
- **Dynamically resolve and import client class based on api_format.** (1 connections) — `backend/app/ai/providers/registry.py`
- **Get or instantiate the LLMProvider for a given AIProviderConfig model.** (1 connections) — `backend/app/ai/providers/registry.py`
- **Evict a provider from the cache (e.g. if it was updated or deleted).** (1 connections) — `backend/app/ai/providers/registry.py`
- **Providers Router: CRUD operations and tests for AI Provider configurations.** (1 connections) — `backend/app/api/providers.py`
- **Universal LLM Gateway persistence: provider configs (any OpenAI-compatible, Anth** (1 connections) — `backend/app/models/ai.py`
- **One connected AI provider/gateway. Covers official APIs (Anthropic,     OpenAI,** (1 connections) — `backend/app/models/ai.py`

## Relationships

- [Core Enums & Types](Core_Enums_%26_Types.md) (8 shared connections)
- [AI Provider Health Check](AI_Provider_Health_Check.md) (5 shared connections)
- [LLM Providers Base](LLM_Providers_Base.md) (4 shared connections)
- [Module: deps.py](Module-_deps.py.md) (3 shared connections)
- [Database Schemas](Database_Schemas.md) (3 shared connections)
- [Module: .__init__()](Module-_.__init__%28%29.md) (1 shared connections)
- [Module: custom.py](Module-_custom.py.md) (1 shared connections)
- [Module: mcp_client.py](Module-_mcp_client.py.md) (1 shared connections)
- [Module: geo_strategy_agent.py](Module-_geo_strategy_agent.py.md) (1 shared connections)
- [Module: main.py](Module-_main.py.md) (1 shared connections)
- [Module: auth.py](Module-_auth.py.md) (1 shared connections)

## Source Files

- `backend/app/ai/providers/capabilities.py`
- `backend/app/ai/providers/registry.py`
- `backend/app/api/providers.py`
- `backend/app/models/ai.py`

## Audit Trail

- EXTRACTED: 63 (66%)
- INFERRED: 32 (34%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*