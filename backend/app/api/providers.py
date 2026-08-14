"""Providers Router: CRUD operations and tests for AI Provider configurations."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.db import get_db
from app.core.security import encrypt_secret
from app.core.enums import AIApiFormat
from app.api.deps import get_current_user, get_current_org_id
from app.models.identity import User
from app.models.ai import AIProviderConfig
from app.schemas.ai import AIProviderConfigCreate, AIProviderConfigOut, AIProviderTestResult, AIProviderProbeRequest, AIProviderProbeResponse
from app.ai.providers.registry import get_provider, invalidate_provider
from app.core.ssrf_guard import SAFE_EVENT_HOOKS
import httpx
from urllib.parse import urlparse

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/providers", tags=["providers"])

@router.get("/", response_model=List[AIProviderConfigOut])
async def list_providers(
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(AIProviderConfig).where(AIProviderConfig.organization_id == org_id)
    result = await db.execute(stmt)
    return list(result.scalars().all())

@router.post("/", response_model=AIProviderConfigOut, status_code=status.HTTP_201_CREATED)
async def create_provider(
    schema: AIProviderConfigCreate,
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db)
):
    # Encrypt api key if present
    encrypted_key = None
    if schema.api_key:
        encrypted_key = encrypt_secret(schema.api_key)

    config = AIProviderConfig(
        organization_id=org_id,
        name=schema.name,
        api_format=schema.api_format,
        base_url=schema.base_url,
        api_key_encrypted=encrypted_key,
        model=schema.model,
        extra_headers=schema.extra_headers,
        timeout_s=schema.timeout_s,
        temperature=schema.temperature,
        top_p=schema.top_p,
        max_tokens=schema.max_tokens,
        custom_request_template=schema.custom_request_template,
        custom_response_text_path=schema.custom_response_text_path,
        custom_response_usage_path=schema.custom_response_usage_path,
        capabilities=schema.capabilities,
        cost_tier=schema.cost_tier,
        is_active=True
    )
    db.add(config)
    await db.commit()
    await db.refresh(config)
    logger.info(f"Created AI Provider Config '{config.name}' (ID: {config.id}) for Org {org_id}")
    return config

@router.delete("/{provider_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_provider(
    provider_id: uuid.UUID,
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(AIProviderConfig).where(
        AIProviderConfig.id == provider_id,
        AIProviderConfig.organization_id == org_id
    )
    result = await db.execute(stmt)
    config = result.scalar_one_or_none()
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Provider configuration not found."
        )
    
    # Invalidate cache
    invalidate_provider(str(provider_id))
    await db.delete(config)
    await db.commit()
    logger.info(f"Deleted AI Provider Config {provider_id}")

@router.put("/{provider_id}", response_model=AIProviderConfigOut)
async def update_provider(
    provider_id: uuid.UUID,
    schema: AIProviderConfigCreate,
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(AIProviderConfig).where(
        AIProviderConfig.id == provider_id,
        AIProviderConfig.organization_id == org_id
    )
    result = await db.execute(stmt)
    config = result.scalar_one_or_none()
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Provider configuration not found."
        )

    config.name = schema.name
    config.api_format = schema.api_format
    config.base_url = schema.base_url
    config.model = schema.model
    config.extra_headers = schema.extra_headers
    config.timeout_s = schema.timeout_s
    config.capabilities = schema.capabilities
    config.cost_tier = schema.cost_tier

    if schema.api_key:
        config.api_key_encrypted = encrypt_secret(schema.api_key)

    await db.commit()
    await db.refresh(config)
    invalidate_provider(str(provider_id))
    logger.info(f"Updated AI Provider Config {provider_id}")
    return config

@router.post("/probe", response_model=AIProviderProbeResponse)
async def probe_provider(
    schema: AIProviderProbeRequest,
    org_id: uuid.UUID = Depends(get_current_org_id)
):
    base_url = schema.base_url
    api_key = schema.api_key or ""
    
    detected_format = "openai"
    detected_model = "gpt-4o"
    capabilities = {
        "reasoning": False,
        "coding": False,
        "tool_use": False,
        "streaming": True,
        "long_context": False,
        "multimodal": False,
        "max_context_tokens": 8192
    }
    cost_tier = 3
    
    parsed = urlparse(base_url)
    domain = parsed.netloc.lower()
    
    if "anthropic" in domain or "anthropic" in base_url.lower():
        detected_format = "anthropic"
        detected_model = "claude-3-5-sonnet-20241022"
        capabilities.update({
            "coding": True,
            "tool_use": True,
            "long_context": True,
            "multimodal": True,
            "max_context_tokens": 200000
        })
        cost_tier = 4
        name = "Anthropic Gateway"
    else:
        url = f"{base_url.rstrip('/')}/models"
        headers = {}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
            
        try:
            async with httpx.AsyncClient(timeout=5, event_hooks=SAFE_EVENT_HOOKS) as client:
                resp = await client.get(url, headers=headers)
                if resp.status_code == 200:
                    data = resp.json()
                    models = [m["id"] for m in data.get("data", []) if isinstance(m, dict) and "id" in m]
                    if models:
                        best_model = models[0]
                        for m in models:
                            if "gpt-4o" in m.lower() or "sonnet" in m.lower():
                                best_model = m
                                break
                        detected_model = best_model
                        
                        lowered_m = detected_model.lower()
                        if "reasoning" in lowered_m or "o1-" in lowered_m or "o3-" in lowered_m:
                            capabilities["reasoning"] = True
                            capabilities["max_context_tokens"] = 128000
                            cost_tier = 5
                        if "gpt-4" in lowered_m or "sonnet" in lowered_m or "claude-3-5" in lowered_m:
                            capabilities["coding"] = True
                            capabilities["tool_use"] = True
                            capabilities["long_context"] = True
                            capabilities["max_context_tokens"] = 128000
                            cost_tier = 4
                        elif "gpt-3.5" in lowered_m or "haiku" in lowered_m:
                            cost_tier = 2
                            capabilities["max_context_tokens"] = 16384
                        elif "llama" in lowered_m or "mistral" in lowered_m:
                            capabilities["tool_use"] = True
                            capabilities["coding"] = True
        except Exception as e:
            logger.warning(f"Failed to probe {url}: {e}")
            
        name = domain if domain else "AI Provider"
        if name.startswith("api."):
            name = name[4:]
        if name.endswith(".com"):
            name = name[:-4]
        name = name.capitalize()

    return {
        "name": name,
        "api_format": detected_format,
        "model": detected_model,
        "cost_tier": cost_tier,
        "max_context_tokens": capabilities["max_context_tokens"],
        "capabilities": capabilities
    }

@router.post("/{provider_id}/test", response_model=AIProviderTestResult)
async def test_provider_health(
    provider_id: uuid.UUID,
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(AIProviderConfig).where(
        AIProviderConfig.id == provider_id,
        AIProviderConfig.organization_id == org_id
    )
    result = await db.execute(stmt)
    config = result.scalar_one_or_none()
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Provider configuration not found."
        )

    try:
        # Load the client and perform health check
        client = get_provider(config)
        health = await client.health_check()
        
        # Update config health status in DB
        config.last_health_check_at = datetime.now()
        config.last_health_check_ok = health.ok
        await db.commit()
        
        return AIProviderTestResult(
            ok=health.ok,
            latency_ms=health.latency_ms,
            error=health.error,
            discovered_models=health.checked_models
        )
    except Exception as e:
        logger.error(f"Health check failed for provider '{config.name}': {e}")
        config.last_health_check_at = datetime.now()
        config.last_health_check_ok = False
        await db.commit()
        # Don't reflect raw exception text (connection errors, response
        # bodies) to the client — it doubles as an SSRF probe oracle for a
        # provider base_url the caller controls. Full detail is logged above.
        return AIProviderTestResult(ok=False, error="Health check failed. See server logs for details.")
