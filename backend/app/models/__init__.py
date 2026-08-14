"""Import every model module here so Base.metadata is fully populated for
Alembic autogenerate and for `Base.metadata.create_all()` in tests.
"""

from app.models.base import Base  # noqa: F401
from app.models.identity import OrgMembership, Organization, User  # noqa: F401
from app.models.hierarchy import CompetitorSite, Project, Website  # noqa: F401
from app.models.scan import Page, Scan  # noqa: F401
from app.models.issue import (  # noqa: F401
    ActionPlanItem,
    CategoryScore,
    EvidenceArtifact,
    Issue,
    IssueStatusHistory,
)
from app.models.poem import POEMEntry  # noqa: F401
from app.models.prompt_patch import PatchEvent, PatchProposal, PromptTemplate  # noqa: F401
from app.models.notification import NotificationLog, NotificationRule  # noqa: F401
from app.models.ai import AIProviderConfig, AIProviderUsageLog, AITaskAssignment  # noqa: F401
from app.models.analytics import (  # noqa: F401
    BacklinkRecord,
    DomainMetric,
    KeywordPositionHistory,
    KeywordRanking,
)

__all__ = [
    "Base",
    "User",
    "Organization",
    "OrgMembership",
    "Project",
    "Website",
    "CompetitorSite",
    "Scan",
    "Page",
    "Issue",
    "IssueStatusHistory",
    "EvidenceArtifact",
    "CategoryScore",
    "ActionPlanItem",
    "POEMEntry",
    "PromptTemplate",
    "PatchProposal",
    "PatchEvent",
    "NotificationRule",
    "NotificationLog",
    "AIProviderConfig",
    "AITaskAssignment",
    "AIProviderUsageLog",
    "KeywordRanking",
    "BacklinkRecord",
    "DomainMetric",
    "KeywordPositionHistory",
]
