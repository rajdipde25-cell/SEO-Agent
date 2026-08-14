"""The audit plugin contract.

Every category (Technical SEO, On-Page SEO, Content Quality, Search
Essentials, Core Web Vitals, Performance, Mobile Usability, E-E-A-T,
GEO/AI Search Readiness, Accessibility, Security, Schema Validation,
Internal Linking, Competitor Benchmarking — plus any future/custom category
dropped into audits/plugins/) implements `AuditPlugin` and nothing else.
The engine, scoring, exports, AI prompt generation, and patch system all
operate ONLY on the `Issue`/`Evidence` dataclasses defined here — a plugin
that returns anything else is a bug in that plugin, not a special case
elsewhere in the system.

Hard rule: no Issue may be constructed without at least one Evidence entry
and an explicit confidence_score. Deterministic, rule-based checks (e.g. a
missing meta description, a 404 status code) should use confidence_score of
1.0. Heuristic/proxy checks (e.g. E-E-A-T signals, GEO readiness, thin
content detection) MUST use a confidence_score below 0.7 and should say so
plainly in `description` — never present a heuristic as a verified fact.
"""

from __future__ import annotations

import abc
import importlib
import pkgutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from app.core.enums import Severity, TechStack


@dataclass
class Evidence:
    """Raw proof for a single Issue. Keep this concrete and inspectable —
    a reviewer should be able to look at `description` + `snippet`/`raw_data`
    and independently verify the finding without trusting the plugin.
    """

    description: str
    snippet: str | None = None
    raw_data: dict[str, Any] | None = None
    # Filled in by the engine when the artifact is persisted via evidence_store
    artifact_id: str | None = None
    source_url: str | None = None


@dataclass
class Issue:
    rule_id: str
    category: str
    title: str
    description: str
    evidence: list[Evidence]
    affected_urls: list[str]
    severity: Severity
    business_impact: str
    seo_impact: str
    confidence_score: float
    implementation_guidance: str
    google_doc_url: str | None = None
    tech_stack_guidance: dict[str, str] = field(default_factory=dict)
    ai_prompt: str | None = None

    def __post_init__(self) -> None:
        if not self.evidence:
            raise ValueError(
                f"Issue '{self.rule_id}' was constructed with no Evidence — "
                "every issue must be independently verifiable."
            )
        if not (0.0 <= self.confidence_score <= 1.0):
            raise ValueError(
                f"Issue '{self.rule_id}' confidence_score must be in [0.0, 1.0]"
            )
        if self.confidence_score < 0.7 and "heuristic" not in self.description.lower() \
                and "proxy" not in self.description.lower():
            # Not fatal — plugins vary in wording — but flagged so it's caught in review/tests.
            self.description += (
                "\n\n[Note: this is a heuristic proxy signal, not a verified fact.]"
            )


@dataclass
class ScanContext:
    """Everything a plugin needs to run, assembled by the orchestrator before
    any plugin executes. Plugins are read-only with respect to this object.
    """

    website_id: str
    root_url: str
    tech_stack: TechStack
    tech_stack_signals: list[str]
    pages: list[dict[str, Any]]  # crawled page records (url, status_code, html, headers, ...)
    competitor_urls: list[str] = field(default_factory=list)
    config: dict[str, Any] = field(default_factory=dict)


class AuditPlugin(abc.ABC):
    """Base class every audit module implements."""

    #: Stable identifier, e.g. "technical_seo", "geo_ai_search". Used as Issue.category.
    plugin_id: str = ""
    #: Human-readable category name shown in the dashboard.
    display_name: str = ""

    @abc.abstractmethod
    def run(self, context: ScanContext) -> list[Issue]:
        """Analyze `context` and return the Issues found. Must not raise for
        "no issues found" — return an empty list. Should not raise for
        partial/missing data either — degrade gracefully and note reduced
        confidence rather than crashing the whole scan.
        """
        raise NotImplementedError


class PluginRegistry:
    """Discovers and holds AuditPlugin implementations.

    Convention: each category lives in its own `audits/<category>/` package
    and registers itself via `@register_plugin`. Custom/third-party checks can
    be dropped into `audits/plugins/` with zero changes to core code.
    """

    _plugins: dict[str, type[AuditPlugin]] = {}

    @classmethod
    def register(cls, plugin_cls: type[AuditPlugin]) -> type[AuditPlugin]:
        if not plugin_cls.plugin_id:
            raise ValueError(f"{plugin_cls.__name__} must set plugin_id")
        cls._plugins[plugin_cls.plugin_id] = plugin_cls
        return plugin_cls

    @classmethod
    def all(cls) -> list[type[AuditPlugin]]:
        return list(cls._plugins.values())

    @classmethod
    def get(cls, plugin_id: str) -> type[AuditPlugin] | None:
        return cls._plugins.get(plugin_id)

    @classmethod
    def discover(cls) -> None:
        """Import every module under app.audits.* (excluding this file) so
        their @register_plugin decorators run. Safe to call repeatedly.
        """
        import app.audits as audits_pkg

        package_path = Path(audits_pkg.__file__).parent
        for module_info in pkgutil.walk_packages([str(package_path)], prefix="app.audits."):
            if module_info.name.endswith(".base"):
                continue
            importlib.import_module(module_info.name)


def register_plugin(plugin_cls: type[AuditPlugin]) -> type[AuditPlugin]:
    """Decorator form of PluginRegistry.register for use in plugin modules."""
    return PluginRegistry.register(plugin_cls)
