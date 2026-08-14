"""Import all integration modules so their @register_integration decorators run.
Import order doesn't matter; each is optional and self-contained.
"""

from app.integrations.base import (  # noqa: F401
    Integration,
    IntegrationRegistry,
    IntegrationStatus,
)
from app.integrations import notifications  # noqa: F401
from app.integrations import performance_data  # noqa: F401
from app.integrations import seo_data  # noqa: F401
from app.integrations import vcs  # noqa: F401


def all_integration_statuses() -> list[IntegrationStatus]:
    """Report every known integration and whether it's configured — powers the
    Settings > Integrations page."""
    return IntegrationRegistry.all_statuses()
