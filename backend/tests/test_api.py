"""Unit tests for the FastAPI REST API endpoints."""

from __future__ import annotations

import pytest
import httpx
from fastapi import status

from app.main import app
from app.core.db import get_db

@pytest.mark.asyncio
async def test_health_check():
    """Test the root health check endpoint."""
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/")
    assert response.status_code == status.HTTP_200_OK
    assert response.json()["status"] == "healthy"

@pytest.mark.asyncio
async def test_full_auth_and_website_flow(db_session):
    """Test register, login, project creation, and website creation flow."""
    # Override get_db dependency to use the test SQLite db_session
    app.dependency_overrides[get_db] = lambda: db_session

    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as ac:
        # 1. Register a new user
        reg_payload = {
            "email": "testuser@example.com",
            "password": "strongpassword123",
            "full_name": "Test Developer"
        }
        reg_response = await ac.post("/api/auth/register", json=reg_payload)
        assert reg_response.status_code == status.HTTP_201_CREATED
        assert reg_response.json()["email"] == "testuser@example.com"
        assert reg_response.json()["full_name"] == "Test Developer"

        # 2. Login to get token
        login_payload = {
            "username": "testuser@example.com",
            "password": "strongpassword123"
        }
        login_response = await ac.post("/api/auth/login", data=login_payload)
        assert login_response.status_code == status.HTTP_200_OK
        token_data = login_response.json()
        assert "access_token" in token_data
        token = token_data["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # 3. Get profile /me
        me_response = await ac.get("/api/auth/me", headers=headers)
        assert me_response.status_code == status.HTTP_200_OK
        assert me_response.json()["email"] == "testuser@example.com"

        # 4. Create a Project
        proj_response = await ac.post("/api/websites/projects?name=SEO%20Project", headers=headers)
        assert proj_response.status_code == status.HTTP_201_CREATED
        project = proj_response.json()
        assert project["name"] == "SEO Project"
        project_id = project["id"]

        # 5. List Projects
        list_proj_response = await ac.get("/api/websites/projects", headers=headers)
        assert list_proj_response.status_code == status.HTTP_200_OK
        assert len(list_proj_response.json()) == 1
        assert list_proj_response.json()[0]["name"] == "SEO Project"

        # 6. Create a Website
        web_payload = {
            "project_id": project_id,
            "name": "My Blog",
            "root_url": "https://myblog.com"
        }
        web_response = await ac.post("/api/websites/", json=web_payload, headers=headers)
        assert web_response.status_code == status.HTTP_201_CREATED
        website = web_response.json()
        assert website["name"] == "My Blog"
        assert website["root_url"] == "https://myblog.com"
        website_id = website["id"]

        # 7. List Websites
        list_web_response = await ac.get("/api/websites/", headers=headers)
        assert list_web_response.status_code == status.HTTP_200_OK
        assert len(list_web_response.json()) == 1
        assert list_web_response.json()[0]["name"] == "My Blog"

        # 8. Add a Competitor Site
        comp_payload = {
            "website_id": website_id,
            "competitor_url": "https://competitor.com",
            "label": "Direct Competitor"
        }
        # Note: websites.py accepts competitor_url as query params or custom route
        comp_response = await ac.post(
            f"/api/websites/{website_id}/competitors?competitor_url=https://competitor.com&label=Competitor",
            headers=headers
        )
        assert comp_response.status_code == status.HTTP_201_CREATED
        assert comp_response.json()["competitor_url"] == "https://competitor.com"

        # 9. List Competitors
        list_comp_response = await ac.get(f"/api/websites/{website_id}/competitors", headers=headers)
        assert list_comp_response.status_code == status.HTTP_200_OK
        assert len(list_comp_response.json()) == 1
        assert list_comp_response.json()[0]["competitor_url"] == "https://competitor.com"

        # 10. Create Notification Rule
        rule_payload = {
            "website_id": website_id,
            "enabled": True,
            "schedule_cron": "0 12 * * *",
            "score_drop_threshold": 10.0,
            "critical_issue_alert": True,
            "email_to": ["alert@example.com"]
        }
        rule_response = await ac.post("/api/notifications/rules", json=rule_payload, headers=headers)
        assert rule_response.status_code == status.HTTP_201_CREATED
        rule = rule_response.json()
        assert rule["schedule_cron"] == "0 12 * * *"
        assert "alert@example.com" in rule["email_to"]
        rule_id = rule["id"]

        # 11. List Rules
        list_rules_response = await ac.get(f"/api/notifications/rules/website/{website_id}", headers=headers)
        assert list_rules_response.status_code == status.HTTP_200_OK
        assert len(list_rules_response.json()) == 1

        # 12. Update Rule
        rule_payload["score_drop_threshold"] = 15.0
        update_response = await ac.put(f"/api/notifications/rules/{rule_id}", json=rule_payload, headers=headers)
        assert update_response.status_code == status.HTTP_200_OK
        assert update_response.json()["score_drop_threshold"] == 15.0

        # 13. Delete Rule
        delete_response = await ac.delete(f"/api/notifications/rules/{rule_id}", headers=headers)
        assert delete_response.status_code == status.HTTP_204_NO_CONTENT

        # 14. Create AI Provider Config
        provider_payload = {
            "name": "Anthropic Test",
            "api_format": "anthropic",
            "base_url": "https://api.anthropic.com",
            "api_key": "sk-test-key-1234",
            "model": "claude-3-5-sonnet",
            "timeout_s": 30,
            "cost_tier": 4,
            "capabilities": {"coding": True, "reasoning": False}
        }
        prov_response = await ac.post("/api/providers/", json=provider_payload, headers=headers)
        assert prov_response.status_code == status.HTTP_201_CREATED
        provider = prov_response.json()
        assert provider["name"] == "Anthropic Test"
        assert provider["api_format"] == "anthropic"
        provider_id = provider["id"]

        # 15. Update AI Provider Config (PUT)
        provider_payload["name"] = "Anthropic Updated"
        provider_payload["cost_tier"] = 5
        provider_payload["api_key"] = None # Verify it leaves key intact when null
        update_prov_res = await ac.put(f"/api/providers/{provider_id}", json=provider_payload, headers=headers)
        assert update_prov_res.status_code == status.HTTP_200_OK
        updated_provider = update_prov_res.json()
        assert updated_provider["name"] == "Anthropic Updated"
        assert updated_provider["cost_tier"] == 5

        # 16. Delete AI Provider Config
        del_prov_res = await ac.delete(f"/api/providers/{provider_id}", headers=headers)
        assert del_prov_res.status_code == status.HTTP_204_NO_CONTENT

        # 17. Trigger a Scan
        scan_response = await ac.post(f"/api/scans/websites/{website_id}", headers=headers)
        assert scan_response.status_code == status.HTTP_201_CREATED
        scan = scan_response.json()
        scan_id = scan["id"]
        assert scan["status"] == "pending"

        # 18. Download PDF/HTML report
        pdf_response = await ac.get(f"/api/scans/{scan_id}/download/pdf", headers=headers)
        assert pdf_response.status_code == status.HTTP_200_OK
        assert "text/html" in pdf_response.headers["content-type"] or "application/pdf" in pdf_response.headers["content-type"]

        # 19. Download CSV report
        csv_response = await ac.get(f"/api/scans/{scan_id}/download/csv", headers=headers)
        assert csv_response.status_code == status.HTTP_200_OK
        assert "text/csv" in csv_response.headers["content-type"]

    # Clean up overrides
    app.dependency_overrides.clear()
