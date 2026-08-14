from __future__ import annotations

import uuid
from datetime import datetime

from app.schemas.common import ORMBase


class KeywordRankingOut(ORMBase):
    id: uuid.UUID
    keyword: str
    position: int
    search_volume: int | None
    cpc: float | None
    url: str | None
    serp_features: list
    updated_at: datetime


class BacklinkRecordOut(ORMBase):
    id: uuid.UUID
    source_url: str
    target_url: str
    anchor_text: str | None
    domain_rating: float | None
    is_dofollow: bool
    updated_at: datetime


class DomainMetricOut(ORMBase):
    id: uuid.UUID
    authority_score: float | None
    organic_keywords_count: int | None
    organic_traffic_est: float | None
    referring_domains: int | None
    total_backlinks: int | None
    snapshot_at: datetime


class KeywordGapItemOut(ORMBase):
    """One keyword compared between the tracked website and a competitor.
    gap_type: "missing" (competitor ranks, we don't — the opportunity list),
    "exclusive" (we rank, competitor doesn't), "stronger" (we rank better),
    "weaker" (competitor ranks better), "shared" (tied position)."""

    keyword: str
    search_volume: int | None
    cpc: float | None
    our_position: int | None
    competitor_position: int | None
    gap_type: str


class KeywordGapOut(ORMBase):
    competitor_url: str
    items: list[KeywordGapItemOut]


class BacklinkGapItemOut(ORMBase):
    """One referring domain compared between the tracked website and a
    competitor. gap_type: "missing" (links to the competitor, not to us — the
    link-building opportunity list), "exclusive" (links to us, not to the
    competitor), "shared" (links to both)."""

    referring_domain: str
    referring_domain_rank: int | None
    our_backlinks: int | None
    competitor_backlinks: int | None
    spam_score: int | None
    gap_type: str


class BacklinkGapOut(ORMBase):
    competitor_url: str
    items: list[BacklinkGapItemOut]


class KeywordPositionHistoryOut(ORMBase):
    keyword: str
    position: int
    search_volume: int | None
    snapshot_at: datetime


class OnPageCheckItemOut(ORMBase):
    key: str
    label: str
    severity: str


class OnPageCheckOut(ORMBase):
    url: str
    status_code: int | None
    onpage_score: float | None
    title: str | None
    title_length: int | None
    description: str | None
    description_length: int | None
    word_count: int | None
    readability_score: float | None
    checks_passed: int | None
    checks_total: int | None
    failed_checks: list[OnPageCheckItemOut]
