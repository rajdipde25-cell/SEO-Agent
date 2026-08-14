"""Shared enums used across models, audit plugins, the AI layer, and the API.

Kept in one place so the ORM layer and the deterministic audit engine never
drift out of sync on what a valid severity/status/etc. actually is.
"""

from __future__ import annotations

import enum


class Severity(str, enum.Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class IssueStatus(str, enum.Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    FIXED = "fixed"
    IGNORED = "ignored"
    VERIFIED = "verified"


class ScanStatus(str, enum.Enum):
    PENDING = "pending"
    CRAWLING = "crawling"
    AUDITING = "auditing"
    COMPLETED = "completed"
    FAILED = "failed"


class ScanTrigger(str, enum.Enum):
    MANUAL = "manual"
    SCHEDULED = "scheduled"
    API = "api"


class OrgRole(str, enum.Enum):
    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"


class ArtifactType(str, enum.Enum):
    HTML_SNAPSHOT = "html_snapshot"
    SCREENSHOT = "screenshot"
    LIGHTHOUSE_JSON = "lighthouse_json"
    NETWORK_WATERFALL = "network_waterfall"
    HTTP_HEADERS = "http_headers"
    SCHEMA_JSON = "schema_json"
    AXE_RESULTS = "axe_results"
    OTHER = "other"


class POEMChannel(str, enum.Enum):
    PAID = "paid"
    OWNED = "owned"
    EARNED = "earned"


class POEMSource(str, enum.Enum):
    MANUAL = "manual"
    AUTO = "auto"


class PatchStatus(str, enum.Enum):
    PROPOSED = "proposed"
    APPROVED = "approved"
    REJECTED = "rejected"
    APPLIED_EXTERNALLY = "applied_externally"


class PatchGeneratedBy(str, enum.Enum):
    TEMPLATE = "template"
    AI = "ai"


class PatchEventType(str, enum.Enum):
    """Audit-trail event kinds for the closed-loop remediation pipeline."""
    PROPOSED = "proposed"          # a patch proposal was generated
    PR_OPENED = "pr_opened"        # a draft PR/MR was opened for the proposal
    FAILED = "failed"              # generation or VCS push failed
    REJECTED = "rejected"          # a human rejected the proposal


class PromptTool(str, enum.Enum):
    CLAUDE_CODE = "claude_code"
    CURSOR = "cursor"
    COPILOT = "copilot"
    GEMINI_CLI = "gemini_cli"
    MANUAL = "manual"


class AIApiFormat(str, enum.Enum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    MCP = "mcp"
    CUSTOM = "custom"


class AIRoutingMode(str, enum.Enum):
    AUTO = "auto"          # capability-based routing engine decides
    PINNED = "pinned"       # user pinned a specific provider for this task type
    PRIORITY = "priority"    # user-ordered fallback list, first healthy wins


# Well-known AI task types. Not a hard enum on the DB column (kept as plain
# string) so new task types can be introduced by a feature without a migration
# — but these are the ones the built-in routing profiles know about.
class AITaskType:
    REPORT_GENERATION = "report_generation"
    CODE_GENERATION = "code_generation"
    GEO_ANALYSIS = "geo_analysis"
    PATCH_GENERATION = "patch_generation"
    RECOMMENDATION = "recommendation"
    EXECUTIVE_SUMMARY = "executive_summary"


class TechStack(str, enum.Enum):
    NEXTJS = "nextjs"
    REACT = "react"
    WORDPRESS = "wordpress"
    SHOPIFY = "shopify"
    WEBFLOW = "webflow"
    VUE_NUXT = "vue_nuxt"
    ANGULAR = "angular"
    STATIC_HTML = "static_html"
    UNKNOWN = "unknown"
