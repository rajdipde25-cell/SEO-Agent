"""Registry for dynamic resolution and instantiation of AI providers."""

from __future__ import annotations

import logging
from typing import Dict, Type, Any

from app.core.enums import AIApiFormat
from app.ai.providers.base import LLMProvider
from app.ai.providers.capabilities import Capabilities
from app.core.security import decrypt_secret

logger = logging.getLogger(__name__)

# Cache for instantiated provider objects: key -> LLMProvider instance
_providers_cache: Dict[str, LLMProvider] = {}

def get_client_class(api_format: AIApiFormat) -> Type[LLMProvider]:
    """Dynamically resolve and import client class based on api_format."""
    if api_format == AIApiFormat.OPENAI:
        from app.ai.providers.clients.openai_compatible import OpenAICompatibleProvider
        return OpenAICompatibleProvider
    elif api_format == AIApiFormat.ANTHROPIC:
        from app.ai.providers.clients.anthropic_compatible import AnthropicCompatibleProvider
        return AnthropicCompatibleProvider
    elif api_format == AIApiFormat.MCP:
        from app.ai.providers.clients.mcp_client import MCPClientProvider
        return MCPClientProvider
    elif api_format == AIApiFormat.CUSTOM:
        from app.ai.providers.clients.custom import CustomProvider
        return CustomProvider
    else:
        raise ValueError(f"Unsupported API format: {api_format}")

def get_provider(config: Any) -> LLMProvider:
    """Get or instantiate the LLMProvider for a given AIProviderConfig model."""
    provider_id = str(config.id)
    
    if provider_id in _providers_cache:
        return _providers_cache[provider_id]
        
    # Decrypt API key if present
    api_key: str | None = None
    if config.api_key_encrypted:
        try:
            api_key = decrypt_secret(config.api_key_encrypted)
        except Exception as e:
            logger.error(f"Failed to decrypt API key for provider {config.name}: {e}")
            
    # Resolve capability object
    raw_caps = config.capabilities or {}
    # Make sure we preserve cost_tier in capabilities
    if "cost_tier" not in raw_caps:
        raw_caps["cost_tier"] = config.cost_tier
    capabilities = Capabilities.from_dict(raw_caps)
    
    # Resolve client class
    client_cls = get_client_class(config.api_format)
    
    # Instantiate client
    logger.info(f"Instantiating provider client {config.name} (ID: {provider_id}, Format: {config.api_format})")
    
    # Prepare initialization arguments.
    # Base arguments for all client classes:
    kwargs: dict[str, Any] = {
        "provider_config_id": provider_id,
        "capabilities": capabilities,
        "base_url": config.base_url,
        "model": config.model,
        "api_key": api_key,
        "timeout": config.timeout_s,
        "extra_headers": config.extra_headers or {},
        "temperature": config.temperature,
        "top_p": config.top_p,
        "max_tokens": config.max_tokens,
    }
    
    # Add custom client mappings if format is CUSTOM
    if config.api_format == AIApiFormat.CUSTOM:
        kwargs["custom_request_template"] = config.custom_request_template
        kwargs["custom_response_text_path"] = config.custom_response_text_path
        kwargs["custom_response_usage_path"] = config.custom_response_usage_path

    provider = client_cls(**kwargs)
    _providers_cache[provider_id] = provider
    return provider

def invalidate_provider(provider_id: str) -> None:
    """Evict a provider from the cache (e.g. if it was updated or deleted)."""
    provider_id = str(provider_id)
    if provider_id in _providers_cache:
        del _providers_cache[provider_id]
        logger.info(f"Evicted provider {provider_id} from cache.")
