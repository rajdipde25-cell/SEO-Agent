# Module: ssrf_guard.py

> 9 nodes · cohesion 0.31

## Key Concepts

- **block_private_network_requests()** (6 connections) — `backend/app/core/ssrf_guard.py`
- **ssrf_guard.py** (5 connections) — `backend/app/core/ssrf_guard.py`
- **BlockedURLError** (3 connections) — `backend/app/core/ssrf_guard.py`
- **_is_disallowed_ip()** (2 connections) — `backend/app/core/ssrf_guard.py`
- **_resolve_host_ips()** (2 connections) — `backend/app/core/ssrf_guard.py`
- **SSRF guard for outbound requests to attacker-influenceable URLs (crawl targets,** (1 connections) — `backend/app/core/ssrf_guard.py`
- **Raised when a request targets a disallowed (private/internal) address.** (1 connections) — `backend/app/core/ssrf_guard.py`
- **httpx `request` event hook: raise `BlockedURLError` (a     `httpx.RequestError`** (1 connections) — `backend/app/core/ssrf_guard.py`
- **Request** (1 connections)

## Relationships

- No strong cross-community connections detected

## Source Files

- `backend/app/core/ssrf_guard.py`

## Audit Trail

- EXTRACTED: 20 (91%)
- INFERRED: 2 (9%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*