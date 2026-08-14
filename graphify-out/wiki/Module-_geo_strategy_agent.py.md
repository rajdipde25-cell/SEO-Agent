# Module: geo_strategy_agent.py

> 16 nodes · cohesion 0.14

## Key Concepts

- **execute_chat()** (15 connections) — `backend/app/ai/providers/gateway.py`
- **generate_strategy()** (6 connections) — `backend/app/ai/agents/geo_strategy_agent.py`
- **enrich_guidance()** (6 connections) — `backend/app/ai/agents/recommendation_agent.py`
- **geo_strategy_agent.py** (3 connections) — `backend/app/ai/agents/geo_strategy_agent.py`
- **_deterministic_strategy()** (3 connections) — `backend/app/ai/agents/geo_strategy_agent.py`
- **record_success()** (3 connections) — `backend/app/ai/providers/health.py`
- **Any** (2 connections)
- **recommendation_agent.py** (2 connections) — `backend/app/ai/agents/recommendation_agent.py`
- **GEO Strategy agent: synthesizes a Generative-Engine-Optimization strategy from t** (1 connections) — `backend/app/ai/agents/geo_strategy_agent.py`
- **Return a GEO strategy doc. AI-enhanced when available, else deterministic.** (1 connections) — `backend/app/ai/agents/geo_strategy_agent.py`
- **Any** (1 connections)
- **Recommendation agent: optionally enriches an issue's remediation advice using th** (1 connections) — `backend/app/ai/agents/recommendation_agent.py`
- **Return improved guidance, or the original if AI is unavailable.** (1 connections) — `backend/app/ai/agents/recommendation_agent.py`
- **AsyncSession** (1 connections)
- **Main entrypoint for AI task execution.          Selects the best provider, execu** (1 connections) — `backend/app/ai/providers/gateway.py`
- **Reset the failure counter on a successful invocation.** (1 connections) — `backend/app/ai/providers/health.py`

## Relationships

- [LLM Providers Base](LLM_Providers_Base.md) (4 shared connections)
- [AI Provider Health Check](AI_Provider_Health_Check.md) (4 shared connections)
- [Module: patch_agent.py](Module-_patch_agent.py.md) (2 shared connections)
- [Module: gateway.py](Module-_gateway.py.md) (2 shared connections)
- [Module: .from_dict()](Module-_.from_dict%28%29.md) (1 shared connections)
- [POEM Entry Builder](POEM_Entry_Builder.md) (1 shared connections)

## Source Files

- `backend/app/ai/agents/geo_strategy_agent.py`
- `backend/app/ai/agents/recommendation_agent.py`
- `backend/app/ai/providers/gateway.py`
- `backend/app/ai/providers/health.py`

## Audit Trail

- EXTRACTED: 33 (69%)
- INFERRED: 15 (31%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*