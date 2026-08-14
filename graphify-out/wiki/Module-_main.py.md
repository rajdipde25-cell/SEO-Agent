# Module: main.py

> 18 nodes · cohesion 0.13

## Key Concepts

- **FastAPI** (13 connections)
- **main.py** (6 connections) — `backend/app/main.py`
- **test_cors_config.py** (6 connections) — `backend/tests/test_cors_config.py`
- **test_api.py** (5 connections) — `backend/tests/test_api.py`
- **lifespan()** (4 connections) — `backend/app/main.py`
- **root()** (2 connections) — `backend/app/main.py`
- **test_full_auth_and_website_flow()** (2 connections) — `backend/tests/test_api.py`
- **test_health_check()** (2 connections) — `backend/tests/test_api.py`
- **FastAPI Application Entrypoint.** (1 connections) — `backend/app/main.py`
- **Startup: mark any scans that were interrupted mid-run as FAILED.** (1 connections) — `backend/app/main.py`
- **Health check endpoint for the API service.** (1 connections) — `backend/app/main.py`
- **Unit tests for the FastAPI REST API endpoints.** (1 connections) — `backend/tests/test_api.py`
- **Test the root health check endpoint.** (1 connections) — `backend/tests/test_api.py`
- **Test register, login, project creation, and website creation flow.** (1 connections) — `backend/tests/test_api.py`
- **Regression test for the CORS hardening: allow_origins must be an explicit list (** (1 connections) — `backend/tests/test_cors_config.py`
- **test_allowed_origin_is_echoed_back()** (1 connections) — `backend/tests/test_cors_config.py`
- **test_disallowed_origin_is_not_echoed_back()** (1 connections) — `backend/tests/test_cors_config.py`
- **test_preflight_for_disallowed_origin_rejects()** (1 connections) — `backend/tests/test_cors_config.py`

## Relationships

- [API Routers: Issues & Users](API_Routers-_Issues_%26_Users.md) (3 shared connections)
- [Module: analytics.py](Module-_analytics.py.md) (1 shared connections)
- [Module: auth.py](Module-_auth.py.md) (1 shared connections)
- [Module: deps.py](Module-_deps.py.md) (1 shared connections)
- [Module: notifications.py](Module-_notifications.py.md) (1 shared connections)
- [Module: poem.py](Module-_poem.py.md) (1 shared connections)
- [Module: .from_dict()](Module-_.from_dict%28%29.md) (1 shared connections)
- [Module: websites.py](Module-_websites.py.md) (1 shared connections)

## Source Files

- `backend/app/main.py`
- `backend/tests/test_api.py`
- `backend/tests/test_cors_config.py`

## Audit Trail

- EXTRACTED: 49 (98%)
- INFERRED: 1 (2%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*