"""Circuit Breaker & Provider Health Tracking.

Keeps track of consecutive request failures per provider configuration to trip
the circuit breaker and dynamically mark providers as unhealthy.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Dict

logger = logging.getLogger(__name__)

# Map of provider_config_id (string/UUID) -> breaker status
_breaker_states: Dict[str, dict] = {}

# Configuration constants
FAILURE_THRESHOLD = 3          # number of consecutive failures before tripping
COOLDOWN_PERIOD_SECONDS = 60    # seconds to wait before checking again when in TRIP state

def get_now() -> datetime:
    return datetime.now(timezone.utc)

def record_success(provider_id: str) -> None:
    """Reset the failure counter on a successful invocation."""
    provider_id = str(provider_id)
    if provider_id not in _breaker_states:
        _breaker_states[provider_id] = {
            "failures": 0,
            "tripped": False,
            "last_failure_at": None,
        }
    else:
        state = _breaker_states[provider_id]
        state["failures"] = 0
        state["tripped"] = False
        state["last_failure_at"] = None

def record_failure(provider_id: str) -> None:
    """Increment consecutive failures and trip the breaker if threshold is hit."""
    provider_id = str(provider_id)
    now = get_now()
    if provider_id not in _breaker_states:
        _breaker_states[provider_id] = {
            "failures": 1,
            "tripped": False,
            "last_failure_at": now,
        }
    else:
        state = _breaker_states[provider_id]
        state["failures"] += 1
        state["last_failure_at"] = now
        if state["failures"] >= FAILURE_THRESHOLD:
            if not state["tripped"]:
                logger.warning(
                    f"Circuit breaker tripped for provider {provider_id} "
                    f"after {state['failures']} consecutive failures."
                )
            state["tripped"] = True

def is_healthy(provider_id: str) -> bool:
    """Check if the circuit breaker is closed (healthy) or if cooldown has expired."""
    provider_id = str(provider_id)
    if provider_id not in _breaker_states:
        return True
    
    state = _breaker_states[provider_id]
    if not state["tripped"]:
        return True
        
    # If tripped, check if the cooldown period has elapsed
    now = get_now()
    last_fail = state["last_failure_at"]
    if last_fail and (now - last_fail) > timedelta(seconds=COOLDOWN_PERIOD_SECONDS):
        logger.info(f"Circuit breaker cooldown expired for provider {provider_id}. Attempting recovery.")
        # Put into a half-open state (reset failures slightly but keep tripped=False so one test request goes through)
        state["tripped"] = False
        return True
        
    return False
