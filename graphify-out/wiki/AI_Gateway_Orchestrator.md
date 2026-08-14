# AI Gateway Orchestrator

> 45 nodes · cohesion 0.12

## Key Concepts

- **TechStack** (36 connections) — `backend/app/core/enums.py`
- **IssueLike** (14 connections) — `backend/app/ai/prompts/library.py`
- **library.py** (13 connections) — `backend/app/ai/prompts/library.py`
- **generator.py** (11 connections) — `backend/app/patches/generator.py`
- **PatchResult** (10 connections) — `backend/app/patches/generator.py`
- **orchestrator.py** (8 connections) — `backend/app/ai/orchestrator.py`
- **render_prompt()** (8 connections) — `backend/app/ai/prompts/library.py`
- **_stack_guidance()** (8 connections) — `backend/app/ai/prompts/library.py`
- **PromptTool** (8 connections) — `backend/app/core/enums.py`
- **generate_patch()** (7 connections) — `backend/app/patches/generator.py`
- **Any** (7 connections)
- **_snapshot_diff()** (7 connections) — `backend/app/patches/generator.py`
- **build_ai_prompt()** (6 connections) — `backend/app/ai/orchestrator.py`
- **_coerce_stack()** (6 connections) — `backend/app/ai/orchestrator.py`
- **Any** (6 connections)
- **_manual()** (6 connections) — `backend/app/ai/prompts/library.py`
- **_url_block()** (6 connections) — `backend/app/ai/prompts/library.py`
- **build_prompt_pack()** (5 connections) — `backend/app/ai/orchestrator.py`
- **generate_ai_patch()** (5 connections) — `backend/app/ai/orchestrator.py`
- **render_prompt_for_tool()** (5 connections) — `backend/app/ai/orchestrator.py`
- **_claude_code()** (5 connections) — `backend/app/ai/prompts/library.py`
- **_cursor()** (5 connections) — `backend/app/ai/prompts/library.py`
- **default_ai_prompt()** (5 connections) — `backend/app/ai/prompts/library.py`
- **_gemini_cli()** (5 connections) — `backend/app/ai/prompts/library.py`
- **render_all_tools()** (5 connections) — `backend/app/ai/prompts/library.py`
- *... and 20 more nodes in this community*

## Relationships

- [Core Enums & Types](Core_Enums_%26_Types.md) (4 shared connections)
- [Audit Discovery & Settings](Audit_Discovery_%26_Settings.md) (3 shared connections)
- [Database Schemas](Database_Schemas.md) (3 shared connections)
- [Audit Plugins Base](Audit_Plugins_Base.md) (3 shared connections)
- [API Routers: Issues & Users](API_Routers-_Issues_%26_Users.md) (2 shared connections)
- [Module: tech_stack.py](Module-_tech_stack.py.md) (2 shared connections)
- [Module: Raw proof for a single Issue. Keep this concrete and inspectable —     a reviewe](Module-_Raw_proof_for_a_single_Issue._Keep_this_concrete_and_inspectable_%E2%80%94_____a_reviewe.md) (1 shared connections)
- [Orchestrator Execution Context](Orchestrator_Execution_Context.md) (1 shared connections)
- [Module: technical_seo.py](Module-_technical_seo.py.md) (1 shared connections)

## Source Files

- `backend/app/ai/orchestrator.py`
- `backend/app/ai/prompts/library.py`
- `backend/app/core/enums.py`
- `backend/app/patches/generator.py`

## Audit Trail

- EXTRACTED: 212 (81%)
- INFERRED: 50 (19%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*