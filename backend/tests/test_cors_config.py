"""Regression test for the CORS hardening: allow_origins must be an explicit
list (from Settings.cors_allowed_origins), not "*". Combining a wildcard
origin with allow_credentials=True lets any website read authenticated
responses via CORS — the middleware only echoes back an Origin that's in the
configured allow-list.
"""

from __future__ import annotations

import httpx
import pytest
from fastapi import status

from app.main import app


@pytest.mark.asyncio
async def test_allowed_origin_is_echoed_back():
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/", headers={"Origin": "http://localhost:5173"})
    assert response.status_code == status.HTTP_200_OK
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"


@pytest.mark.asyncio
async def test_disallowed_origin_is_not_echoed_back():
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/", headers={"Origin": "https://evil.example.com"})
    assert response.status_code == status.HTTP_200_OK
    assert "access-control-allow-origin" not in response.headers


@pytest.mark.asyncio
async def test_preflight_for_disallowed_origin_rejects():
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.options(
            "/",
            headers={
                "Origin": "https://evil.example.com",
                "Access-Control-Request-Method": "GET",
            },
        )
    assert "access-control-allow-origin" not in response.headers
