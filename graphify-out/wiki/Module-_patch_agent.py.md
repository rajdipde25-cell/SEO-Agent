# Module: patch_agent.py

> 13 nodes · cohesion 0.21

## Key Concepts

- **generate_patch_diff()** (7 connections) — `backend/app/ai/agents/patch_agent.py`
- **issue_to_context()** (7 connections) — `backend/app/ai/context/builder.py`
- **builder.py** (4 connections) — `backend/app/ai/context/builder.py`
- **issues_summary_context()** (4 connections) — `backend/app/ai/context/builder.py`
- **redact()** (3 connections) — `backend/app/ai/context/builder.py`
- **patch_agent.py** (2 connections) — `backend/app/ai/agents/patch_agent.py`
- **Any** (2 connections)
- **Any** (1 connections)
- **Patch agent: AI-assisted generation of a *review-only* unified diff for issues t** (1 connections) — `backend/app/ai/agents/patch_agent.py`
- **Return a unified diff string, or None if unavailable/declined.** (1 connections) — `backend/app/ai/agents/patch_agent.py`
- **Builds compact, safe LLM context from audit data.  Two rules enforced here:   1.** (1 connections) — `backend/app/ai/context/builder.py`
- **Serialize an Issue (dataclass or ORM row) into a minimal dict for prompts.** (1 connections) — `backend/app/ai/context/builder.py`
- **A scan-level summary for report/GEO/executive generation.** (1 connections) — `backend/app/ai/context/builder.py`

## Relationships

- [Module: geo_strategy_agent.py](Module-_geo_strategy_agent.py.md) (2 shared connections)
- [LLM Providers Base](LLM_Providers_Base.md) (1 shared connections)

## Source Files

- `backend/app/ai/agents/patch_agent.py`
- `backend/app/ai/context/builder.py`

## Audit Trail

- EXTRACTED: 28 (80%)
- INFERRED: 7 (20%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*