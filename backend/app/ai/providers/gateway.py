"""Universal AI Gateway: coordinates task routing, execution, retries, and usage logging."""

from __future__ import annotations

import logging
import uuid
import time
from typing import Set

from app.models.ai import AIProviderUsageLog
from app.ai.providers.base import ChatMessage, ChatResult, ProviderError
from app.ai.providers.registry import get_provider
from app.ai.providers.router import route_task
from app.ai.providers.health import record_success, record_failure

logger = logging.getLogger(__name__)

def _estimate_cost(cost_tier: int, tokens_in: int | None, tokens_out: int | None) -> float:
    t_in = tokens_in or 0
    t_out = tokens_out or 0
    # Standard blended pricing estimates (per 1k tokens) for cost tiers 1-5
    rates = {
        1: (0.00015 / 1000, 0.0006 / 1000),  # e.g., gemini-flash, gpt-4o-mini
        2: (0.0015 / 1000, 0.0045 / 1000),  # e.g., claude-haiku, gpt-3.5
        3: (0.003 / 1000, 0.015 / 1000),   # blended standard
        4: (0.008 / 1000, 0.024 / 1000),   # e.g., claude-sonnet
        5: (0.015 / 1000, 0.075 / 1000)    # e.g., claude-opus, gpt-4-detail
    }
    rate_in, rate_out = rates.get(cost_tier, (0.0015 / 1000, 0.0045 / 1000))
    return (t_in * rate_in) + (t_out * rate_out)

async def _log_usage(
    provider_id: uuid.UUID,
    task_type: str,
    success: bool,
    latency_ms: int,
    tokens_in: int | None = None,
    tokens_out: int | None = None,
    cost_tier: int = 2,
    error: str | None = None,
) -> None:
    """Persist an AI usage log in its own independent transaction.

    Opens a separate session so this commit never touches the caller's
    pending writes (scan results, issues, scores, etc.).
    """
    from app.core.db import AsyncSessionLocal

    cost = _estimate_cost(cost_tier, tokens_in, tokens_out) if success else None
    log = AIProviderUsageLog(
        provider_config_id=provider_id,
        task_type=task_type,
        tokens_in=tokens_in,
        tokens_out=tokens_out,
        cost_estimate_usd=cost,
        latency_ms=latency_ms,
        success=success,
        error=error,
    )
    async with AsyncSessionLocal() as session:
        session.add(log)
        try:
            await session.commit()
        except Exception as exc:
            logger.error("Failed to save AI usage log: %s", exc)
            await session.rollback()

async def execute_chat(
    db: AsyncSession,
    organization_id: uuid.UUID,
    task_type: str,
    messages: list[ChatMessage],
    *,
    temperature: float | None = None,
    top_p: float | None = None,
    max_tokens: int | None = None,
) -> ChatResult | None:
    """Main entrypoint for AI task execution.
    
    Selects the best provider, executes the completion call, handles circuit
    breaking, retries dynamically on other available providers if needed,
    and logs usage statistics.
    """
    excluded_ids: Set[str] = set()
    max_retries = 3
    retry_count = 0

    while retry_count < max_retries:
        # 1. Ask router to select a provider
        provider_config = await route_task(
            db, organization_id, task_type, excluded_provider_ids=excluded_ids
        )
        
        if not provider_config:
            logger.warning(f"No available or healthy providers found for task '{task_type}' after {retry_count} retries.")
            return None

        provider_id_str = str(provider_config.id)
        start_time = time.perf_counter()
        
        try:
            # 2. Instantiate provider client
            provider_client = get_provider(provider_config)
            
            # 3. Call Chat completion
            logger.info(f"Executing AI task '{task_type}' using provider '{provider_config.name}' (attempt {retry_count + 1})")
            result = await provider_client.chat(
                messages,
                temperature=temperature,
                top_p=top_p,
                max_tokens=max_tokens
            )
            
            # Record success and reset failure state
            record_success(provider_id_str)
            latency = int((time.perf_counter() - start_time) * 1000)
            
            # Log usage asynchronously
            await _log_usage(
                provider_config.id,
                task_type,
                success=True,
                latency_ms=latency,
                tokens_in=result.tokens_in,
                tokens_out=result.tokens_out,
                cost_tier=provider_config.cost_tier or 2,
            )
            return result

        except ProviderError as e:
            latency = int((time.perf_counter() - start_time) * 1000)
            logger.error(f"Provider '{provider_config.name}' failed with ProviderError: {e}")
            
            # Record failure in circuit breaker
            record_failure(provider_id_str)
            
            # Log failure in database
            await _log_usage(
                provider_config.id,
                task_type,
                success=False,
                latency_ms=latency,
                error=str(e),
                cost_tier=provider_config.cost_tier or 2,
            )

            if e.retryable:
                excluded_ids.add(provider_id_str)
                retry_count += 1
                logger.info(f"Retrying task '{task_type}' on next available provider (Retry {retry_count}/{max_retries})")
                continue
            else:
                # Non-retryable error, return None to trigger fallback immediately
                logger.warning(f"Non-retryable provider error: {e}. Aborting task execution.")
                return None
                
        except Exception as e:
            # Catch all unexpected connection or logic errors
            latency = int((time.perf_counter() - start_time) * 1000)
            logger.error(f"Unexpected error calling provider '{provider_config.name}': {e}")
            
            record_failure(provider_id_str)
            
            await _log_usage(
                provider_config.id,
                task_type,
                success=False,
                latency_ms=latency,
                error=str(e),
                cost_tier=provider_config.cost_tier or 2,
            )

            # Treat unexpected errors as retryable, exclude and fall back
            excluded_ids.add(provider_id_str)
            retry_count += 1
            continue

    logger.error(f"Max retries reached ({max_retries}) executing task '{task_type}' on Org '{organization_id}'.")
    return None
