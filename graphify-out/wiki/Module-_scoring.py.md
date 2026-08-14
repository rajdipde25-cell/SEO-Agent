# Module: scoring.py

> 20 nodes · cohesion 0.20

## Key Concepts

- **scoring.py** (9 connections) — `backend/app/engine/scoring.py`
- **score_all_categories()** (9 connections) — `backend/app/engine/scoring.py`
- **ScoredIssue** (8 connections) — `backend/app/engine/scoring.py`
- **score_category()** (6 connections) — `backend/app/engine/scoring.py`
- **test_scoring.py** (6 connections) — `backend/tests/test_scoring.py`
- **_issue()** (6 connections) — `backend/tests/test_scoring.py`
- **CategoryScoreResult** (5 connections) — `backend/app/engine/scoring.py`
- **compute_composite_scores()** (5 connections) — `backend/app/engine/scoring.py`
- **deduction_for()** (4 connections) — `backend/app/engine/scoring.py`
- **test_compute_composite_scores_weights_clean_categories_in()** (4 connections) — `backend/tests/test_scoring.py`
- **test_compute_composite_scores_all_clean_is_100()** (3 connections) — `backend/tests/test_scoring.py`
- **test_score_all_categories_includes_clean_categories_as_100()** (3 connections) — `backend/tests/test_scoring.py`
- **test_score_all_categories_omits_clean_categories_without_known_categories()** (3 connections) — `backend/tests/test_scoring.py`
- **normalize_category()** (2 connections) — `backend/app/engine/scoring.py`
- **_url_factor()** (2 connections) — `backend/app/engine/scoring.py`
- **Transparent, versioned scoring.  Design goals (per platform requirements): every** (1 connections) — `backend/app/engine/scoring.py`
- **Score every category that has issues, plus every category in     `known_categori** (1 connections) — `backend/app/engine/scoring.py`
- **Minimal issue view scoring needs — decouples scoring from the ORM/dataclass.** (1 connections) — `backend/app/engine/scoring.py`
- **Score a single category from its issues, with a fully transparent breakdown.** (1 connections) — `backend/app/engine/scoring.py`
- **Regression tests for the composite-scoring bug: clean categories (zero issues) m** (1 connections) — `backend/tests/test_scoring.py`

## Relationships

- [Audit Plugins Base](Audit_Plugins_Base.md) (3 shared connections)
- [Audit Discovery & Settings](Audit_Discovery_%26_Settings.md) (1 shared connections)

## Source Files

- `backend/app/engine/scoring.py`
- `backend/tests/test_scoring.py`

## Audit Trail

- EXTRACTED: 66 (82%)
- INFERRED: 14 (18%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*