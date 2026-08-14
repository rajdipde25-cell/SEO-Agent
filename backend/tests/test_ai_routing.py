"""Unit tests for the Intelligent AI Routing Engine."""

from __future__ import annotations

import pytest
import uuid
from unittest.mock import AsyncMock, patch

from app.models.identity import Organization
from app.models.ai import AIProviderConfig, AITaskAssignment
from app.core.enums import AIApiFormat, AIRoutingMode, Severity
from app.core.enums import AITaskType
from app.ai.providers.router import route_task
from app.ai.providers.gateway import execute_chat
from app.ai.providers.base import ChatMessage, ChatResult, ProviderError
from app.ai.providers.health import is_healthy, record_success, record_failure, _breaker_states

@pytest.fixture(autouse=True)
def reset_circuit_breaker():
    """Ensure circuit breaker state is clean before each test."""
    _breaker_states.clear()

@pytest.mark.asyncio
async def test_capability_based_routing(db_session):
    # 1. Setup Organization
    org = Organization(id=uuid.uuid4(), name="Test Org")
    db_session.add(org)
    await db_session.commit()

    # 2. Add two providers: one with coding, one without
    provider_coding = AIProviderConfig(
        id=uuid.uuid4(),
        organization_id=org.id,
        name="Coding Expert Model",
        api_format=AIApiFormat.OPENAI,
        base_url="https://api.openai.com/v1",
        model="gpt-4o",
        capabilities={"coding": True, "max_context_tokens": 128000},
        cost_tier=4,
        is_active=True
    )
    provider_general = AIProviderConfig(
        id=uuid.uuid4(),
        organization_id=org.id,
        name="General Model",
        api_format=AIApiFormat.OPENAI,
        base_url="https://api.openai.com/v1",
        model="gpt-4o-mini",
        capabilities={"coding": False, "max_context_tokens": 16000},
        cost_tier=1,
        is_active=True
    )
    db_session.add_all([provider_coding, provider_general])
    await db_session.commit()

    # 3. Route code generation task (requires coding, min_context_tokens=16000)
    routed = await route_task(db_session, org.id, AITaskType.CODE_GENERATION)
    assert routed is not None
    assert routed.id == provider_coding.id

    # 4. Route executive summary task (no strict coding requirement, prefers reasoning, general model is cheaper)
    routed_general = await route_task(db_session, org.id, AITaskType.EXECUTIVE_SUMMARY)
    assert routed_general is not None
    assert routed_general.id == provider_general.id

@pytest.mark.asyncio
async def test_pinned_and_priority_overrides(db_session):
    # Setup Org
    org = Organization(id=uuid.uuid4(), name="Test Org")
    db_session.add(org)
    await db_session.commit()

    p1 = AIProviderConfig(
        id=uuid.uuid4(), organization_id=org.id, name="P1",
        api_format=AIApiFormat.OPENAI, base_url="http://api", model="m1", is_active=True
    )
    p2 = AIProviderConfig(
        id=uuid.uuid4(), organization_id=org.id, name="P2",
        api_format=AIApiFormat.OPENAI, base_url="http://api", model="m2", is_active=True
    )
    db_session.add_all([p1, p2])
    await db_session.commit()

    # Pinned routing
    assignment_pinned = AITaskAssignment(
        organization_id=org.id,
        task_type="custom_task",
        routing_mode=AIRoutingMode.PINNED,
        provider_config_ids=[str(p2.id)]
    )
    db_session.add(assignment_pinned)
    await db_session.commit()

    routed = await route_task(db_session, org.id, "custom_task")
    assert routed is not None
    assert routed.id == p2.id

    # Priority fallback routing
    assignment_priority = AITaskAssignment(
        organization_id=org.id,
        task_type="priority_task",
        routing_mode=AIRoutingMode.PRIORITY,
        provider_config_ids=[str(p2.id), str(p1.id)]
    )
    db_session.add(assignment_priority)
    await db_session.commit()

    # Make p2 unhealthy to trigger fallback to p1
    record_failure(str(p2.id))
    record_failure(str(p2.id))
    record_failure(str(p2.id))  # Trips breaker
    assert not is_healthy(str(p2.id))

    routed_fallback = await route_task(db_session, org.id, "priority_task")
    assert routed_fallback is not None
    assert routed_fallback.id == p1.id

@pytest.mark.asyncio
async def test_gateway_retry_and_circuit_breaker(db_session):
    org = Organization(id=uuid.uuid4(), name="Test Org")
    db_session.add(org)
    await db_session.commit()

    p1 = AIProviderConfig(
        id=uuid.uuid4(), organization_id=org.id, name="P1",
        api_format=AIApiFormat.OPENAI, base_url="http://api", model="m1", is_active=True
    )
    p2 = AIProviderConfig(
        id=uuid.uuid4(), organization_id=org.id, name="P2",
        api_format=AIApiFormat.OPENAI, base_url="http://api", model="m2", is_active=True
    )
    db_session.add_all([p1, p2])
    await db_session.commit()

    # Assign priority task
    assignment = AITaskAssignment(
        organization_id=org.id,
        task_type="retry_task",
        routing_mode=AIRoutingMode.PRIORITY,
        provider_config_ids=[str(p1.id), str(p2.id)]
    )
    db_session.add(assignment)
    await db_session.commit()

    # Mock provider clients
    mock_p1_client = AsyncMock()
    mock_p1_client.chat.side_effect = ProviderError("Temporary rate limit", retryable=True)

    mock_p2_client = AsyncMock()
    mock_p2_client.chat.return_value = ChatResult(text="Success response", tokens_in=10, tokens_out=15)

    def mock_get_provider(config):
        if config.id == p1.id:
            return mock_p1_client
        return mock_p2_client

    messages = [ChatMessage(role="user", content="hello")]

    # _log_usage now opens its own independent AsyncSessionLocal session.
    # Track calls so we can verify logging happened without cross-session DB reads.
    log_calls: list[dict] = []

    async def _fake_log_usage(provider_id, task_type, success, latency_ms, **kwargs):
        log_calls.append({"provider_id": provider_id, "success": success,
                          "error": kwargs.get("error")})

    with (
        patch("app.ai.providers.gateway.get_provider", side_effect=mock_get_provider),
        patch("app.ai.providers.gateway._log_usage", side_effect=_fake_log_usage),
    ):
        result = await execute_chat(db_session, org.id, "retry_task", messages)

        # Verify p1 failed and p2 succeeded
        assert result is not None
        assert result.text == "Success response"
        mock_p1_client.chat.assert_called_once()
        mock_p2_client.chat.assert_called_once()

        # Check circuit breaker: p1 should have logged 1 failure, but is still healthy (threshold=3)
        assert is_healthy(str(p1.id))

        # Verify _log_usage was called twice: once for p1 failure, once for p2 success
        assert len(log_calls) == 2
        assert log_calls[0]["provider_id"] == p1.id
        assert not log_calls[0]["success"]
        assert log_calls[0]["error"] == "Temporary rate limit"

        assert log_calls[1]["provider_id"] == p2.id
        assert log_calls[1]["success"]
