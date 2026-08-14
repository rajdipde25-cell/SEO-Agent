# LLM Providers Base

> 34 nodes · cohesion 0.11

## Key Concepts

- **ChatMessage** (23 connections) — `backend/app/ai/providers/base.py`
- **AnthropicCompatibleProvider** (15 connections) — `backend/app/ai/providers/clients/anthropic_compatible.py`
- **OpenAICompatibleProvider** (15 connections) — `backend/app/ai/providers/clients/openai_compatible.py`
- **LLMProvider** (14 connections) — `backend/app/ai/providers/base.py`
- **ChatResult** (13 connections) — `backend/app/ai/providers/base.py`
- **ProviderHealth** (11 connections) — `backend/app/ai/providers/base.py`
- **base.py** (6 connections) — `backend/app/ai/providers/base.py`
- **.chat()** (6 connections) — `backend/app/ai/providers/clients/anthropic_compatible.py`
- **.chat()** (6 connections) — `backend/app/ai/providers/clients/openai_compatible.py`
- **.chat()** (5 connections) — `backend/app/ai/providers/base.py`
- **.health_check()** (5 connections) — `backend/app/ai/providers/clients/openai_compatible.py`
- **.stream()** (4 connections) — `backend/app/ai/providers/base.py`
- **.health_check()** (4 connections) — `backend/app/ai/providers/clients/anthropic_compatible.py`
- **.stream()** (4 connections) — `backend/app/ai/providers/clients/anthropic_compatible.py`
- **._get_headers()** (4 connections) — `backend/app/ai/providers/clients/openai_compatible.py`
- **.stream()** (4 connections) — `backend/app/ai/providers/clients/openai_compatible.py`
- **.health_check()** (3 connections) — `backend/app/ai/providers/base.py`
- **._get_headers()** (3 connections) — `backend/app/ai/providers/clients/anthropic_compatible.py`
- **.list_models()** (3 connections) — `backend/app/ai/providers/clients/openai_compatible.py`
- **.list_models()** (2 connections) — `backend/app/ai/providers/base.py`
- **anthropic_compatible.py** (2 connections) — `backend/app/ai/providers/clients/anthropic_compatible.py`
- **.__init__()** (2 connections) — `backend/app/ai/providers/clients/anthropic_compatible.py`
- **openai_compatible.py** (2 connections) — `backend/app/ai/providers/clients/openai_compatible.py`
- **LLMProvider — the interface every AI backend (official API, OpenAI-/ Anthropic-c** (1 connections) — `backend/app/ai/providers/base.py`
- **Implemented by each concrete client in app.ai.providers.clients.*** (1 connections) — `backend/app/ai/providers/base.py`
- *... and 9 more nodes in this community*

## Relationships

- [Module: mcp_client.py](Module-_mcp_client.py.md) (14 shared connections)
- [Module: .__init__()](Module-_.__init__%28%29.md) (9 shared connections)
- [Module: custom.py](Module-_custom.py.md) (8 shared connections)
- [Module: geo_strategy_agent.py](Module-_geo_strategy_agent.py.md) (4 shared connections)
- [Module: .from_dict()](Module-_.from_dict%28%29.md) (4 shared connections)
- [AI Provider Health Check](AI_Provider_Health_Check.md) (2 shared connections)
- [Module: patch_agent.py](Module-_patch_agent.py.md) (1 shared connections)
- [POEM Entry Builder](POEM_Entry_Builder.md) (1 shared connections)

## Source Files

- `backend/app/ai/providers/base.py`
- `backend/app/ai/providers/clients/anthropic_compatible.py`
- `backend/app/ai/providers/clients/openai_compatible.py`

## Audit Trail

- EXTRACTED: 123 (74%)
- INFERRED: 44 (26%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*