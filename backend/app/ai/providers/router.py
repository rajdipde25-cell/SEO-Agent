"""Intelligent capability-matching routing engine for AI task execution."""

from __future__ import annotations

import logging
import uuid
from typing import Set, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.ai import AIProviderConfig, AITaskAssignment
from app.core.enums import AIRoutingMode
from app.ai.providers.capabilities import TASK_CAPABILITY_PROFILES, TaskCapabilityRequirement
from app.ai.providers.health import is_healthy

logger = logging.getLogger(__name__)

async def route_task(
    db: AsyncSession,
    organization_id: uuid.UUID,
    task_type: str,
    *,
    excluded_provider_ids: Set[str] | None = None,
) -> AIProviderConfig | None:
    """Selects the best active and healthy AIProviderConfig for a given task.
    
    Checks User overrides (PINNED/PRIORITY) first, then falls back to capability-based
    matching, scoring cost tiers, preferred capabilities, and user preferences.
    """
    excluded_ids = excluded_provider_ids or set()
    logger.info(f"Routing task '{task_type}' for Org '{organization_id}'. Excluded: {excluded_ids}")

    # 1. Fetch task assignment configuration
    stmt = select(AITaskAssignment).where(
        AITaskAssignment.organization_id == organization_id,
        AITaskAssignment.task_type == task_type
    )
    result = await db.execute(stmt)
    assignment: AITaskAssignment | None = result.scalar_one_or_none()

    # 2. Fetch all active providers for the organization
    prov_stmt = select(AIProviderConfig).where(
        AIProviderConfig.organization_id == organization_id,
        AIProviderConfig.is_active == True
    )
    prov_result = await db.execute(prov_stmt)
    all_active_providers = list(prov_result.scalars().all())

    if not all_active_providers:
        logger.warning(f"No active AI providers configured for Org '{organization_id}'.")
        return None

    # Filter out unhealthy (tripped circuit breaker) or explicitly excluded providers
    healthy_providers = [
        p for p in all_active_providers
        if str(p.id) not in excluded_ids and is_healthy(str(p.id))
    ]

    if not healthy_providers:
        logger.warning("All active AI providers are currently unhealthy or excluded.")
        return None

    # 3. Handle overrides (PINNED / PRIORITY)
    if assignment:
        pref_ids = [str(pid) for pid in assignment.provider_config_ids]
        
        if assignment.routing_mode == AIRoutingMode.PINNED and pref_ids:
            pinned_id = pref_ids[0]
            pinned_provider = next((p for p in healthy_providers if str(p.id) == pinned_id), None)
            if pinned_provider:
                logger.info(f"Routed task '{task_type}' to PINNED provider '{pinned_provider.name}' ({pinned_provider.id})")
                return pinned_provider
            logger.warning(f"Pinned provider '{pinned_id}' for task '{task_type}' is unavailable. Falling back to auto-routing.")

        elif assignment.routing_mode == AIRoutingMode.PRIORITY and pref_ids:
            for pid in pref_ids:
                provider = next((p for p in healthy_providers if str(p.id) == pid), None)
                if provider:
                    logger.info(f"Routed task '{task_type}' to PRIORITY provider '{provider.name}' ({provider.id})")
                    return provider
            logger.warning(f"No priority-listed providers for task '{task_type}' are healthy/available. Falling back to auto-routing.")

    # 4. Capability-based Auto-Routing (AIRoutingMode.AUTO or Fallback)
    profile = TASK_CAPABILITY_PROFILES.get(task_type) or TaskCapabilityRequirement()
    eligible_providers = []

    for provider in healthy_providers:
        provider_caps = provider.capabilities or {}
        
        # Check required capabilities
        meets_requirements = True
        for req in profile.required:
            if not provider_caps.get(req, False):
                meets_requirements = False
                break
                
        if not meets_requirements:
            continue

        # Check context length constraint
        max_context = provider_caps.get("max_context_tokens", provider.max_tokens or 8192)
        if max_context < profile.min_context_tokens:
            continue

        eligible_providers.append(provider)

    if not eligible_providers:
        logger.warning(f"No healthy provider meets the capability requirements for task '{task_type}' (Required: {profile.required}, Min Context: {profile.min_context_tokens}).")
        # In case strict matching fails, fall back to any healthy provider to avoid failing completely
        eligible_providers = healthy_providers

    # 5. Score eligible providers
    scored_providers = []
    preferred_hint_ids = set()
    if assignment and assignment.provider_config_ids:
        preferred_hint_ids = {str(pid) for pid in assignment.provider_config_ids}

    for provider in eligible_providers:
        provider_caps = provider.capabilities or {}
        score = 100.0

        # Cost penalty: prefer lower cost tiers (cost_tier ranges 1-5, default 2)
        cost_tier = provider.cost_tier or provider_caps.get("cost_tier", 2)
        score += (5 - cost_tier) * 15.0

        # Preferred capabilities bonus
        for pref in profile.preferred:
            if provider_caps.get(pref, False):
                score += 25.0

        # User preference hint bonus (if specified in routing assignment provider list)
        if str(provider.id) in preferred_hint_ids:
            score += 40.0

        # Context length small bonus
        max_context = provider_caps.get("max_context_tokens", provider.max_tokens or 8192)
        score += min(max_context / 10000.0, 10.0)

        scored_providers.append((score, provider))

    # Sort by score descending, breaking ties with cost tier (lower is better) and max context
    scored_providers.sort(
        key=lambda x: (
            x[0], 
            -(x[1].cost_tier or 2), 
            x[1].capabilities.get("max_context_tokens", 0) if x[1].capabilities else 0
        ),
        reverse=True
    )

    best_provider = scored_providers[0][1]
    best_score = scored_providers[0][0]
    logger.info(f"Auto-routed task '{task_type}' to provider '{best_provider.name}' ({best_provider.id}) with score {best_score:.2f}")
    return best_provider
