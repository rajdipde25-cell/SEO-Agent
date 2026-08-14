"""Integration framework.

Every external integration is OPTIONAL. Each declares whether it's configured
(from settings/credentials) and exposes a uniform health()/status. Code that
uses an integration must check `is_configured()` first and degrade gracefully
when it's not — the audit engine never depends on any integration being on.
"""

from __future__ import annotations

import abc
from dataclasses import dataclass

from app.core.config import Settings, get_settings


@dataclass
class IntegrationStatus:
    key: str
    name: str
    category: str  # "analytics" | "performance" | "seo_data" | "notifications" | "vcs"
    configured: bool
    detail: str = ""


class Integration(abc.ABC):
    key: str = ""
    name: str = ""
    category: str = "other"

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    @abc.abstractmethod
    def is_configured(self) -> bool:
        """True only when all required credentials/config are present."""

    def status(self) -> IntegrationStatus:
        configured = self.is_configured()
        return IntegrationStatus(
            key=self.key,
            name=self.name,
            category=self.category,
            configured=configured,
            detail="Ready" if configured else "Not configured (optional)",
        )


class IntegrationRegistry:
    _integrations: list[type[Integration]] = []

    @classmethod
    def register(cls, integ_cls: type[Integration]) -> type[Integration]:
        cls._integrations.append(integ_cls)
        return integ_cls

    @classmethod
    def all_statuses(cls) -> list[IntegrationStatus]:
        return [integ_cls().status() for integ_cls in cls._integrations]

    @classmethod
    def get(cls, key: str) -> Integration | None:
        for integ_cls in cls._integrations:
            if integ_cls.key == key:
                return integ_cls()
        return None


def register_integration(cls: type[Integration]) -> type[Integration]:
    return IntegrationRegistry.register(cls)
