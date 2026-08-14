# HTTP Client & Network Util

> 30 nodes · cohesion 0.09

## Key Concepts

- **get_http_client()** (6 connections) — `backend/app/core/http_client.py`
- **test_http_client_pooling.py** (6 connections) — `backend/tests/test_http_client_pooling.py`
- **ChromeUXReport** (5 connections) — `backend/app/integrations/performance_data.py`
- **PageSpeedInsights** (5 connections) — `backend/app/integrations/performance_data.py`
- **GitHubIntegration** (5 connections) — `backend/app/integrations/vcs.py`
- **.create_issue()** (4 connections) — `backend/app/integrations/vcs.py`
- **GitLabIntegration** (4 connections) — `backend/app/integrations/vcs.py`
- **test_crux_and_github_calls_share_the_same_pooled_client()** (4 connections) — `backend/tests/test_http_client_pooling.py`
- **http_client.py** (3 connections) — `backend/app/core/http_client.py`
- **performance_data.py** (3 connections) — `backend/app/integrations/performance_data.py`
- **.fetch()** (3 connections) — `backend/app/integrations/performance_data.py`
- **.is_configured()** (3 connections) — `backend/app/integrations/performance_data.py`
- **.fetch()** (3 connections) — `backend/app/integrations/performance_data.py`
- **vcs.py** (3 connections) — `backend/app/integrations/vcs.py`
- **.create_issue()** (3 connections) — `backend/app/integrations/vcs.py`
- **.is_configured()** (3 connections) — `backend/app/integrations/vcs.py`
- **test_pagespeed_insights_uses_the_shared_pooled_client()** (3 connections) — `backend/tests/test_http_client_pooling.py`
- **MonkeyPatch** (2 connections)
- **aclose_http_client()** (1 connections) — `backend/app/core/http_client.py`
- **AsyncClient** (1 connections)
- **Process-lifetime shared httpx.AsyncClient for outbound integration calls.  Integ** (1 connections) — `backend/app/core/http_client.py`
- **.is_configured()** (1 connections) — `backend/app/integrations/performance_data.py`
- **PageSpeed Insights + Chrome UX Report integrations.  Real HTTP clients against G** (1 connections) — `backend/app/integrations/performance_data.py`
- **.is_configured()** (1 connections) — `backend/app/integrations/vcs.py`
- **Version-control integrations for Auto-Fix Mode's "Developer Tasks" output.  STRI** (1 connections) — `backend/app/integrations/vcs.py`
- *... and 5 more nodes in this community*

## Relationships

- [Module: base.py](Module-_base.py.md) (4 shared connections)

## Source Files

- `backend/app/core/http_client.py`
- `backend/app/integrations/performance_data.py`
- `backend/app/integrations/vcs.py`
- `backend/tests/test_http_client_pooling.py`

## Audit Trail

- EXTRACTED: 66 (82%)
- INFERRED: 14 (18%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*