# AI Provider Health Check

> 23 nodes · cohesion 0.12

## Key Concepts

- **route_task()** (11 connections) — `backend/app/ai/providers/router.py`
- **AITaskAssignment** (11 connections) — `backend/app/models/ai.py`
- **test_gateway_retry_and_circuit_breaker()** (9 connections) — `backend/tests/test_ai_routing.py`
- **test_pinned_and_priority_overrides()** (7 connections) — `backend/tests/test_ai_routing.py`
- **health.py** (6 connections) — `backend/app/ai/providers/health.py`
- **is_healthy()** (6 connections) — `backend/app/ai/providers/health.py`
- **record_failure()** (5 connections) — `backend/app/ai/providers/health.py`
- **test_ai_routing.py** (5 connections) — `backend/tests/test_ai_routing.py`
- **get_now()** (4 connections) — `backend/app/ai/providers/health.py`
- **test_capability_based_routing()** (4 connections) — `backend/tests/test_ai_routing.py`
- **datetime** (2 connections)
- **router.py** (2 connections) — `backend/app/ai/providers/router.py`
- **reset_circuit_breaker()** (2 connections) — `backend/tests/test_ai_routing.py`
- **AIProviderConfig** (1 connections)
- **Circuit Breaker & Provider Health Tracking.  Keeps track of consecutive request** (1 connections) — `backend/app/ai/providers/health.py`
- **Increment consecutive failures and trip the breaker if threshold is hit.** (1 connections) — `backend/app/ai/providers/health.py`
- **Check if the circuit breaker is closed (healthy) or if cooldown has expired.** (1 connections) — `backend/app/ai/providers/health.py`
- **AsyncSession** (1 connections)
- **Intelligent capability-matching routing engine for AI task execution.** (1 connections) — `backend/app/ai/providers/router.py`
- **Selects the best active and healthy AIProviderConfig for a given task.** (1 connections) — `backend/app/ai/providers/router.py`
- **Maps a task type to a routing strategy: auto (capability router decides),     pi** (1 connections) — `backend/app/models/ai.py`
- **Unit tests for the Intelligent AI Routing Engine.** (1 connections) — `backend/tests/test_ai_routing.py`
- **Ensure circuit breaker state is clean before each test.** (1 connections) — `backend/tests/test_ai_routing.py`

## Relationships

- [Module: .from_dict()](Module-_.from_dict%28%29.md) (5 shared connections)
- [Module: geo_strategy_agent.py](Module-_geo_strategy_agent.py.md) (4 shared connections)
- [Module: auth.py](Module-_auth.py.md) (4 shared connections)
- [Database Schemas](Database_Schemas.md) (3 shared connections)
- [Core Enums & Types](Core_Enums_%26_Types.md) (2 shared connections)
- [LLM Providers Base](LLM_Providers_Base.md) (2 shared connections)
- [Module: .__init__()](Module-_.__init__%28%29.md) (1 shared connections)
- [Module: mcp_client.py](Module-_mcp_client.py.md) (1 shared connections)

## Source Files

- `backend/app/ai/providers/health.py`
- `backend/app/ai/providers/router.py`
- `backend/app/models/ai.py`
- `backend/tests/test_ai_routing.py`

## Audit Trail

- EXTRACTED: 49 (58%)
- INFERRED: 35 (42%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*