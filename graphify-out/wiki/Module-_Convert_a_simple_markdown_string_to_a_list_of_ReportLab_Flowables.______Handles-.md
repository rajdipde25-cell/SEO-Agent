# Module: Convert a simple markdown string to a list of ReportLab Flowables.      Handles:

> 7 nodes · cohesion 0.29

## Key Concepts

- **build_pdf()** (7 connections) — `backend/app/export/builders.py`
- **_markdown_to_flowables()** (4 connections) — `backend/app/export/builders.py`
- **.test_build_pdf_with_unicode()** (3 connections) — `backend/tests/test_phase2.py`
- **_effort_label()** (2 connections) — `backend/app/export/builders.py`
- **_grade()** (2 connections) — `backend/app/export/builders.py`
- **Convert a simple markdown string to a list of ReportLab Flowables.      Handles:** (1 connections) — `backend/app/export/builders.py`
- **build_pdf must not corrupt accented characters in the output bytes.** (1 connections) — `backend/tests/test_phase2.py`

## Relationships

- [Module: builders.py](Module-_builders.py.md) (4 shared connections)
- [Module: Bitstream Vera fonts must be registered at import time.](Module-_Bitstream_Vera_fonts_must_be_registered_at_import_time.md) (3 shared connections)
- [API Routers: Issues & Users](API_Routers-_Issues_%26_Users.md) (1 shared connections)

## Source Files

- `backend/app/export/builders.py`
- `backend/tests/test_phase2.py`

## Audit Trail

- EXTRACTED: 17 (85%)
- INFERRED: 3 (15%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*