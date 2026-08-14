"""Native SEO analytics: verifies fetch_* upsert-in-place (no duplicate rows
on a second sync) and that unconfigured DataForSEO short-circuits to empty
results rather than raising.
"""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import select

from app.models.analytics import DomainMetric, KeywordPositionHistory, KeywordRanking
from app.models.hierarchy import Project, Website
from app.models.identity import Organization
from app import native_seo

RANKED_KEYWORDS_PAYLOAD = {
    "tasks": [
        {
            "result": [
                {
                    "items": [
                        {
                            "keyword_data": {
                                "keyword": "site intelligence",
                                "keyword_info": {"search_volume": 500, "cpc": 2.5},
                            },
                            "ranked_serp_element": {
                                "serp_item": {
                                    "rank_absolute": 3,
                                    "url": "https://example.com/page",
                                    "type": "featured_snippet",
                                }
                            },
                        }
                    ]
                }
            ]
        }
    ]
}

DOMAIN_RANK_PAYLOAD = {
    "tasks": [
        {"result": [{"rank": 42, "metrics": {"organic": {"count": 100, "etv": 250.5}}}]}
    ]
}

BACKLINKS_SUMMARY_PAYLOAD = {
    "tasks": [{"result": [{"referring_domains": 10, "backlinks": 20}]}]
}


@pytest.fixture(autouse=True)
def mock_dataforseo(monkeypatch: pytest.MonkeyPatch):
    async def ranked_keywords(self, target, limit=100):
        return RANKED_KEYWORDS_PAYLOAD

    async def domain_rank_overview(self, target):
        return DOMAIN_RANK_PAYLOAD

    async def backlinks_summary(self, target):
        return BACKLINKS_SUMMARY_PAYLOAD

    monkeypatch.setattr(native_seo.DataForSEO, "is_configured", lambda self: True)
    monkeypatch.setattr(native_seo.DataForSEO, "ranked_keywords", ranked_keywords)
    monkeypatch.setattr(native_seo.DataForSEO, "domain_rank_overview", domain_rank_overview)
    monkeypatch.setattr(native_seo.DataForSEO, "backlinks_summary", backlinks_summary)


async def _make_website(db_session) -> uuid.UUID:
    org = Organization(name="Acme")
    db_session.add(org)
    await db_session.commit()
    project = Project(organization_id=org.id, name="P1")
    db_session.add(project)
    await db_session.commit()
    website = Website(project_id=project.id, name="Site", root_url="https://example.com")
    db_session.add(website)
    await db_session.commit()
    return website.id


@pytest.mark.asyncio
async def test_fetch_keyword_rankings_upserts_in_place(db_session):
    website_id = await _make_website(db_session)

    rows = await native_seo.fetch_keyword_rankings(website_id, "https://example.com", db_session)
    assert len(rows) == 1
    assert rows[0].position == 3

    # Second sync with an updated position must update, not duplicate.
    RANKED_KEYWORDS_PAYLOAD["tasks"][0]["result"][0]["items"][0]["ranked_serp_element"]["serp_item"]["rank_absolute"] = 1
    rows = await native_seo.fetch_keyword_rankings(website_id, "https://example.com", db_session)
    assert len(rows) == 1
    assert rows[0].position == 1

    total = (
        await db_session.execute(select(KeywordRanking).where(KeywordRanking.website_id == website_id))
    ).scalars().all()
    assert len(total) == 1


@pytest.mark.asyncio
async def test_fetch_keyword_rankings_also_records_position_history(db_session):
    """Unlike KeywordRanking (upserted in place), KeywordPositionHistory
    accumulates one row per sync so /keywords/{keyword}/history has a trend
    to chart."""
    website_id = await _make_website(db_session)

    RANKED_KEYWORDS_PAYLOAD["tasks"][0]["result"][0]["items"][0]["ranked_serp_element"]["serp_item"]["rank_absolute"] = 3
    await native_seo.fetch_keyword_rankings(website_id, "https://example.com", db_session)

    RANKED_KEYWORDS_PAYLOAD["tasks"][0]["result"][0]["items"][0]["ranked_serp_element"]["serp_item"]["rank_absolute"] = 1
    await native_seo.fetch_keyword_rankings(website_id, "https://example.com", db_session)

    history = (
        await db_session.execute(
            select(KeywordPositionHistory)
            .where(KeywordPositionHistory.website_id == website_id)
            .order_by(KeywordPositionHistory.created_at.asc())
        )
    ).scalars().all()
    assert len(history) == 2
    assert [row.position for row in history] == [3, 1]
    assert all(row.keyword == "site intelligence" for row in history)


@pytest.mark.asyncio
async def test_fetch_domain_overview_inserts_new_snapshot_each_call(db_session):
    """DomainMetric is a history table: every successful fetch inserts a new
    snapshot row (never updates in place), so /analytics/{id}/history has
    multiple points to chart."""
    website_id = await _make_website(db_session)

    metric = await native_seo.fetch_domain_overview(website_id, "https://example.com", db_session)
    assert metric.authority_score == 42
    assert metric.referring_domains == 10

    metric2 = await native_seo.fetch_domain_overview(website_id, "https://example.com", db_session)
    assert metric2.id != metric.id

    total = (
        await db_session.execute(select(DomainMetric).where(DomainMetric.website_id == website_id))
    ).scalars().all()
    assert len(total) == 2


@pytest.mark.asyncio
async def test_fetch_returns_empty_when_not_configured(db_session, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(native_seo.DataForSEO, "is_configured", lambda self: False)
    website_id = await _make_website(db_session)

    assert await native_seo.fetch_keyword_rankings(website_id, "https://example.com", db_session) == []
    assert await native_seo.fetch_backlinks(website_id, "https://example.com", db_session) == []
    assert await native_seo.fetch_domain_overview(website_id, "https://example.com", db_session) is None
    assert await native_seo.fetch_keyword_gap("https://example.com", "https://competitor.com") is None
    assert await native_seo.fetch_backlink_gap("https://example.com", "https://competitor.com") is None
    assert await native_seo.fetch_onpage_check("https://example.com") is None

    history = (
        await db_session.execute(
            select(KeywordPositionHistory).where(KeywordPositionHistory.website_id == website_id)
        )
    ).scalars().all()
    assert history == []


DOMAIN_INTERSECTION_SHARED_PAYLOAD = {
    "tasks": [
        {
            "result": [
                {
                    "items": [
                        {
                            # both rank, competitor ahead -> weaker
                            "keyword_data": {
                                "keyword": "seo audit tool",
                                "keyword_info": {"search_volume": 5400, "cpc": 3.2},
                            },
                            "first_domain_serp_element": {"rank_absolute": 8},
                            "second_domain_serp_element": {"rank_absolute": 2},
                        },
                        {
                            # both rank, we're ahead -> stronger
                            "keyword_data": {
                                "keyword": "rank tracker",
                                "keyword_info": {"search_volume": 4100, "cpc": 3.4},
                            },
                            "first_domain_serp_element": {"rank_absolute": 3},
                            "second_domain_serp_element": {"rank_absolute": 9},
                        },
                    ]
                }
            ]
        }
    ]
}

DOMAIN_INTERSECTION_MISSING_PAYLOAD = {
    "tasks": [
        {
            "result": [
                {
                    "items": [
                        {
                            # competitor ranks, we don't -> missing
                            "keyword_data": {
                                "keyword": "backlink checker",
                                "keyword_info": {"search_volume": 8100, "cpc": 4.5},
                            },
                            "second_domain_serp_element": {"rank_absolute": 5},
                        }
                    ]
                }
            ]
        }
    ]
}


@pytest.mark.asyncio
async def test_fetch_keyword_gap_classifies_each_keyword(monkeypatch: pytest.MonkeyPatch):
    async def domain_intersection(self, target1, target2, intersections=True, limit=200):
        return DOMAIN_INTERSECTION_SHARED_PAYLOAD if intersections else DOMAIN_INTERSECTION_MISSING_PAYLOAD

    monkeypatch.setattr(native_seo.DataForSEO, "is_configured", lambda self: True)
    monkeypatch.setattr(native_seo.DataForSEO, "domain_intersection", domain_intersection)

    items = await native_seo.fetch_keyword_gap("https://example.com", "https://competitor.com")
    assert items is not None
    by_keyword = {item["keyword"]: item for item in items}

    assert by_keyword["seo audit tool"]["gap_type"] == "weaker"
    assert by_keyword["seo audit tool"]["our_position"] == 8
    assert by_keyword["seo audit tool"]["competitor_position"] == 2

    assert by_keyword["rank tracker"]["gap_type"] == "stronger"

    assert by_keyword["backlink checker"]["gap_type"] == "missing"
    assert by_keyword["backlink checker"]["our_position"] is None
    assert by_keyword["backlink checker"]["competitor_position"] == 5


BACKLINKS_SHARED_INTERSECTION_PAYLOAD = {
    "tasks": [
        {
            "result": [
                {
                    "items": [
                        {
                            # links to both, competitor has more backlinks from it
                            "domain_intersection": {
                                "1": {"target": "authoritysite.com", "rank": 500, "backlinks": 3, "backlinks_spam_score": 2},
                                "2": {"target": "authoritysite.com", "rank": 500, "backlinks": 40, "backlinks_spam_score": 2},
                            }
                        }
                    ]
                }
            ]
        }
    ]
}

BACKLINKS_MISSING_INTERSECTION_PAYLOAD = {
    "tasks": [
        {
            "result": [
                {
                    "items": [
                        {
                            # links to competitor only -> missing (link opportunity)
                            "domain_intersection": {
                                "1": {"target": "industryblog.com", "rank": 300, "backlinks": 5, "backlinks_spam_score": 1},
                            }
                        }
                    ]
                }
            ]
        }
    ]
}

BACKLINKS_EXCLUSIVE_INTERSECTION_PAYLOAD = {
    "tasks": [
        {
            "result": [
                {
                    "items": [
                        {
                            # links to us only -> exclusive
                            "domain_intersection": {
                                "1": {"target": "ourfan.com", "rank": 100, "backlinks": 2, "backlinks_spam_score": 0},
                            }
                        }
                    ]
                }
            ]
        }
    ]
}


@pytest.mark.asyncio
async def test_fetch_backlink_gap_classifies_each_domain(monkeypatch: pytest.MonkeyPatch):
    async def backlinks_domain_intersection(self, targets, exclude_targets=None, limit=200):
        if len(targets) == 2:
            return BACKLINKS_SHARED_INTERSECTION_PAYLOAD
        if exclude_targets and "example.com" in exclude_targets:
            return BACKLINKS_MISSING_INTERSECTION_PAYLOAD
        return BACKLINKS_EXCLUSIVE_INTERSECTION_PAYLOAD

    monkeypatch.setattr(native_seo.DataForSEO, "is_configured", lambda self: True)
    monkeypatch.setattr(
        native_seo.DataForSEO, "backlinks_domain_intersection", backlinks_domain_intersection
    )

    items = await native_seo.fetch_backlink_gap("https://example.com", "https://competitor.com")
    assert items is not None
    by_domain = {item["referring_domain"]: item for item in items}

    assert by_domain["authoritysite.com"]["gap_type"] == "shared"
    assert by_domain["authoritysite.com"]["our_backlinks"] == 3
    assert by_domain["authoritysite.com"]["competitor_backlinks"] == 40

    assert by_domain["industryblog.com"]["gap_type"] == "missing"
    assert by_domain["industryblog.com"]["our_backlinks"] is None
    assert by_domain["industryblog.com"]["competitor_backlinks"] == 5

    assert by_domain["ourfan.com"]["gap_type"] == "exclusive"
    assert by_domain["ourfan.com"]["our_backlinks"] == 2
    assert by_domain["ourfan.com"]["competitor_backlinks"] is None


INSTANT_PAGE_PAYLOAD = {
    "tasks": [
        {
            "result": [
                {
                    "url": "https://example.com/page",
                    "status_code": 200,
                    "onpage_score": 78,
                    "meta": {
                        "title": "Example Page",
                        "title_length": 13,
                        "description": None,
                        "description_length": 0,
                        "content": {
                            "plain_text_word_count": 812,
                            "flesch_kincaid_readability_index": 61.4,
                        },
                    },
                    "checks": {
                        "no_description": True,
                        "title_too_long": True,
                        "is_https": True,
                        "no_title": False,
                        "no_h1_tag": False,
                        "seo_friendly_url": False,
                    },
                }
            ]
        }
    ]
}


@pytest.mark.asyncio
async def test_fetch_onpage_check_shapes_response(monkeypatch: pytest.MonkeyPatch):
    async def instant_page(self, url):
        return INSTANT_PAGE_PAYLOAD

    monkeypatch.setattr(native_seo.DataForSEO, "is_configured", lambda self: True)
    monkeypatch.setattr(native_seo.DataForSEO, "instant_page", instant_page)

    result = await native_seo.fetch_onpage_check("https://example.com/page")
    assert result is not None

    assert result["url"] == "https://example.com/page"
    assert result["status_code"] == 200
    assert result["onpage_score"] == 78
    assert result["title"] == "Example Page"
    assert result["title_length"] == 13
    assert result["description"] is None
    assert result["description_length"] == 0
    assert result["word_count"] == 812
    assert result["readability_score"] == 61.4

    checks_dict = INSTANT_PAGE_PAYLOAD["tasks"][0]["result"][0]["checks"]
    assert result["checks_total"] == len(checks_dict)
    assert result["checks_passed"] == len(checks_dict) - 2

    assert result["failed_checks"] == [
        {"key": "no_description", "label": "Missing meta description", "severity": "medium"},
        {"key": "title_too_long", "label": "Title tag too long", "severity": "low"},
    ]
