"""Capability descriptors used by the intelligent routing engine.

Every configured provider advertises a Capabilities record (user-declared at
setup and/or auto-probed). Every AI task type declares a
TaskCapabilityRequirement. router.py matches the two.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from app.core.enums import AITaskType


@dataclass
class Capabilities:
    reasoning: bool = False
    coding: bool = False
    tool_use: bool = False
    streaming: bool = False
    long_context: bool = False  # effective context comfortably > ~100k tokens
    multimodal: bool = False
    max_context_tokens: int = 8192
    cost_tier: int = 2  # 1 (cheap) .. 5 (expensive)

    def as_dict(self) -> dict:
        return {
            "reasoning": self.reasoning,
            "coding": self.coding,
            "tool_use": self.tool_use,
            "streaming": self.streaming,
            "long_context": self.long_context,
            "multimodal": self.multimodal,
            "max_context_tokens": self.max_context_tokens,
            "cost_tier": self.cost_tier,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Capabilities":
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


@dataclass
class TaskCapabilityRequirement:
    """What a task type needs vs merely prefers. `required` capabilities
    exclude a provider outright; `preferred` only affect ranking.
    """

    required: list[str] = field(default_factory=list)
    preferred: list[str] = field(default_factory=list)
    min_context_tokens: int = 0


# Built-in routing profiles for the well-known task types. Custom task types
# not listed here default to no required capabilities (any healthy provider
# is eligible), ranked purely by preference/cost.
TASK_CAPABILITY_PROFILES: dict[str, TaskCapabilityRequirement] = {
    AITaskType.CODE_GENERATION: TaskCapabilityRequirement(
        required=["coding"], preferred=["tool_use", "long_context"], min_context_tokens=16000
    ),
    AITaskType.PATCH_GENERATION: TaskCapabilityRequirement(
        required=["coding", "tool_use"], preferred=["long_context"], min_context_tokens=32000
    ),
    AITaskType.REPORT_GENERATION: TaskCapabilityRequirement(
        preferred=["long_context", "reasoning"], min_context_tokens=32000
    ),
    AITaskType.EXECUTIVE_SUMMARY: TaskCapabilityRequirement(
        preferred=["reasoning"], min_context_tokens=8000
    ),
    AITaskType.GEO_ANALYSIS: TaskCapabilityRequirement(
        preferred=["reasoning", "long_context"], min_context_tokens=16000
    ),
    AITaskType.RECOMMENDATION: TaskCapabilityRequirement(
        preferred=["reasoning"], min_context_tokens=8000
    ),
}
