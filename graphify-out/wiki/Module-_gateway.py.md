# Module: gateway.py

> 13 nodes · cohesion 0.18

## Key Concepts

- **_log_usage()** (7 connections) — `backend/app/ai/providers/gateway.py`
- **TestAILoggingIsolation** (7 connections) — `backend/tests/test_phase2.py`
- **gateway.py** (4 connections) — `backend/app/ai/providers/gateway.py`
- **.test_db_parameter_removed()** (3 connections) — `backend/tests/test_phase2.py`
- **.test_signature_has_required_fields()** (3 connections) — `backend/tests/test_phase2.py`
- **_estimate_cost()** (2 connections) — `backend/app/ai/providers/gateway.py`
- **.test_log_usage_opens_own_session()** (2 connections) — `backend/tests/test_phase2.py`
- **Universal AI Gateway: coordinates task routing, execution, retries, and usage lo** (1 connections) — `backend/app/ai/providers/gateway.py`
- **Persist an AI usage log in its own independent transaction.      Opens a separat** (1 connections) — `backend/app/ai/providers/gateway.py`
- **_log_usage must open its own session and never touch the caller's session.** (1 connections) — `backend/tests/test_phase2.py`
- **_log_usage no longer accepts a db parameter in its signature.** (1 connections) — `backend/tests/test_phase2.py`
- **_log_usage signature matches the expected standalone contract.** (1 connections) — `backend/tests/test_phase2.py`
- **_log_usage calls AsyncSessionLocal() independently of any external session.** (1 connections) — `backend/tests/test_phase2.py`

## Relationships

- [Module: geo_strategy_agent.py](Module-_geo_strategy_agent.py.md) (2 shared connections)
- [Core Enums & Types](Core_Enums_%26_Types.md) (2 shared connections)
- [Module: types.py](Module-_types.py.md) (1 shared connections)
- [Module: test_phase2.py](Module-_test_phase2.py.md) (1 shared connections)

## Source Files

- `backend/app/ai/providers/gateway.py`
- `backend/tests/test_phase2.py`

## Audit Trail

- EXTRACTED: 27 (79%)
- INFERRED: 7 (21%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*