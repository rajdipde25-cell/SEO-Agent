# Module: conftest.py

> 13 nodes · cohesion 0.15

## Key Concepts

- **conftest.py** (6 connections) — `backend/tests/conftest.py`
- **SQLiteCompatibleArray** (4 connections) — `backend/tests/conftest.py`
- **db_session()** (3 connections) — `backend/tests/conftest.py`
- **event_loop()** (2 connections) — `backend/tests/conftest.py`
- **compile_array_sqlite()** (1 connections) — `backend/tests/conftest.py`
- **compile_jsonb_sqlite()** (1 connections) — `backend/tests/conftest.py`
- **AsyncSession** (1 connections)
- **Shared pytest configuration and database fixtures.** (1 connections) — `backend/tests/conftest.py`
- **Create an instance of the default event loop for each test case.** (1 connections) — `backend/tests/conftest.py`
- **Provide a transactional in-memory SQLite database session for unit tests.** (1 connections) — `backend/tests/conftest.py`
- **.bind_processor()** (1 connections) — `backend/tests/conftest.py`
- **.result_processor()** (1 connections) — `backend/tests/conftest.py`
- **PG_ARRAY** (1 connections)

## Relationships

- No strong cross-community connections detected

## Source Files

- `backend/tests/conftest.py`

## Audit Trail

- EXTRACTED: 22 (92%)
- INFERRED: 2 (8%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*