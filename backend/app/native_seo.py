"""Native SEO analytics service: pulls domain overview, keyword rankings, and
backlinks from DataForSEO and upserts them into the local DB.

Each function is best-effort: if DataForSEO isn't configured or a call fails,
it returns without raising — app.api.analytics decides how to surface that
(a 503 when a refresh was needed but couldn't run).

Endpoint notes (DataForSEO's real API, not the literal names sometimes used
informally): domain-level overview is dataforseo_labs/google/domain_rank_overview
(there is no "domain_overview" endpoint), and backlinks/summary/live returns
aggregate counts only — per-backlink rows come from backlinks/backlinks/live.
"""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from urllib.parse import urlparse

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.seo_data import DataForSEO
from app.models.analytics import (
    BacklinkRecord,
    DomainMetric,
    KeywordPositionHistory,
    KeywordRanking,
)

logger = logging.getLogger(__name__)


def _domain(root_url: str) -> str:
    netloc = urlparse(root_url).netloc or root_url
    return netloc.removeprefix("www.")


def _task_result(payload: dict | None) -> dict | None:
    """DataForSEO wraps every response as tasks[0].result[0]."""
    if not payload:
        return None
    tasks = payload.get("tasks") or []
    if not tasks:
        return None
    result = tasks[0].get("result") or []
    return result[0] if result else None


async def fetch_domain_overview(
    website_id: uuid.UUID, root_url: str, db: AsyncSession
) -> DomainMetric | None:
    """Insert a new DomainMetric snapshot row (never overwrite in place) so
    /analytics/{id}/history can chart authority/traffic/backlinks over time.
    Callers that only want the latest values should order by snapshot_at desc
    and take the first row (see app.api.analytics)."""
    client = DataForSEO()
    if not client.is_configured():
        return None

    target = _domain(root_url)
    rank_result = _task_result(await client.domain_rank_overview(target))
    summary_result = _task_result(await client.backlinks_summary(target))
    if not rank_result and not summary_result:
        return None

    organic = ((rank_result or {}).get("metrics") or {}).get("organic") or {}

    row = DomainMetric(website_id=website_id, snapshot_at=datetime.now(timezone.utc))
    if rank_result:
        row.authority_score = rank_result.get("rank")
        row.organic_keywords_count = organic.get("count")
        row.organic_traffic_est = organic.get("etv")
    if summary_result:
        row.referring_domains = summary_result.get("referring_domains")
        row.total_backlinks = summary_result.get("backlinks")

    db.add(row)
    await db.commit()
    await db.refresh(row)
    return row


async def fetch_keyword_rankings(
    website_id: uuid.UUID, root_url: str, db: AsyncSession
) -> list[KeywordRanking]:
    """Upserts the "current" KeywordRanking row per keyword, and alongside it
    inserts a new KeywordPositionHistory snapshot row on every call (never
    updated in place), so /analytics/{id}/keywords/{keyword}/history can chart
    position over time (SEMrush's "Position Tracking" tool)."""
    client = DataForSEO()
    if not client.is_configured():
        return []

    result = _task_result(await client.ranked_keywords(_domain(root_url)))
    items = (result or {}).get("items") or []

    rows: list[KeywordRanking] = []
    snapshot_at = datetime.now(timezone.utc)
    for item in items:
        keyword_data = item.get("keyword_data") or {}
        keyword = keyword_data.get("keyword")
        serp_item = (item.get("ranked_serp_element") or {}).get("serp_item") or {}
        position = serp_item.get("rank_absolute") or serp_item.get("rank_group")
        if not keyword or not position:
            continue

        row = (
            await db.execute(
                select(KeywordRanking).where(
                    KeywordRanking.website_id == website_id,
                    KeywordRanking.keyword == keyword,
                )
            )
        ).scalar_one_or_none()
        is_new = row is None
        row = row or KeywordRanking(website_id=website_id, keyword=keyword)

        keyword_info = keyword_data.get("keyword_info") or {}
        search_volume = keyword_info.get("search_volume")
        row.position = position
        row.search_volume = search_volume
        row.cpc = keyword_info.get("cpc")
        row.url = serp_item.get("url")
        row.serp_features = [serp_item["type"]] if serp_item.get("type") else []

        if is_new:
            db.add(row)
        rows.append(row)

        db.add(
            KeywordPositionHistory(
                website_id=website_id,
                keyword=keyword,
                position=position,
                search_volume=search_volume,
                snapshot_at=snapshot_at,
            )
        )

    await db.commit()
    for row in rows:
        await db.refresh(row)
    return rows


async def fetch_keyword_gap(root_url: str, competitor_url: str) -> list[dict] | None:
    """Live keyword-gap comparison against a competitor domain (SEMrush's
    "Keyword Gap" tool). Not persisted — computed fresh on each call from two
    DataForSEO domain_intersection queries, since it's a point-in-time
    comparison rather than something that needs a history table.

    Returns a list of dicts matching KeywordGapItemOut, or None if
    DataForSEO isn't configured / both calls failed.
    """
    client = DataForSEO()
    if not client.is_configured():
        return None

    our_domain = _domain(root_url)
    competitor_domain = _domain(competitor_url)

    shared_result = _task_result(
        await client.domain_intersection(our_domain, competitor_domain, intersections=True)
    )
    missing_result = _task_result(
        await client.domain_intersection(our_domain, competitor_domain, intersections=False)
    )
    if shared_result is None and missing_result is None:
        return None

    items: list[dict] = []

    for item in (shared_result or {}).get("items") or []:
        keyword_data = item.get("keyword_data") or {}
        keyword = keyword_data.get("keyword")
        if not keyword:
            continue
        keyword_info = keyword_data.get("keyword_info") or {}
        our_serp = item.get("first_domain_serp_element") or {}
        competitor_serp = item.get("second_domain_serp_element") or {}
        our_position = our_serp.get("rank_absolute") or our_serp.get("rank_group")
        competitor_position = competitor_serp.get("rank_absolute") or competitor_serp.get("rank_group")

        if our_position is None and competitor_position is not None:
            gap_type = "missing"
        elif our_position is not None and competitor_position is None:
            gap_type = "exclusive"
        elif our_position is not None and competitor_position is not None:
            if our_position < competitor_position:
                gap_type = "stronger"
            elif our_position > competitor_position:
                gap_type = "weaker"
            else:
                gap_type = "shared"
        else:
            continue

        items.append(
            {
                "keyword": keyword,
                "search_volume": keyword_info.get("search_volume"),
                "cpc": keyword_info.get("cpc"),
                "our_position": our_position,
                "competitor_position": competitor_position,
                "gap_type": gap_type,
            }
        )

    seen_keywords = {item["keyword"] for item in items}
    for item in (missing_result or {}).get("items") or []:
        keyword_data = item.get("keyword_data") or {}
        keyword = keyword_data.get("keyword")
        if not keyword or keyword in seen_keywords:
            continue
        keyword_info = keyword_data.get("keyword_info") or {}
        competitor_serp = item.get("second_domain_serp_element") or {}
        competitor_position = competitor_serp.get("rank_absolute") or competitor_serp.get("rank_group")
        if competitor_position is None:
            continue

        items.append(
            {
                "keyword": keyword,
                "search_volume": keyword_info.get("search_volume"),
                "cpc": keyword_info.get("cpc"),
                "our_position": None,
                "competitor_position": competitor_position,
                "gap_type": "missing",
            }
        )
        seen_keywords.add(keyword)

    return items


async def fetch_backlink_gap(root_url: str, competitor_url: str) -> list[dict] | None:
    """Live backlink-gap comparison against a competitor domain (SEMrush's
    "Backlink Gap" tool). Not persisted — computed fresh on each call from
    three DataForSEO backlinks_domain_intersection queries (shared, missing,
    exclusive), since it's a point-in-time comparison rather than something
    that needs a history table.

    Returns a list of dicts matching BacklinkGapItemOut, or None if
    DataForSEO isn't configured / all three calls failed.
    """
    client = DataForSEO()
    if not client.is_configured():
        return None

    our_domain = _domain(root_url)
    competitor_domain = _domain(competitor_url)

    shared_result = _task_result(
        await client.backlinks_domain_intersection({"1": our_domain, "2": competitor_domain})
    )
    missing_result = _task_result(
        await client.backlinks_domain_intersection({"1": competitor_domain}, exclude_targets=[our_domain])
    )
    exclusive_result = _task_result(
        await client.backlinks_domain_intersection({"1": our_domain}, exclude_targets=[competitor_domain])
    )
    if shared_result is None and missing_result is None and exclusive_result is None:
        return None

    items: list[dict] = []
    seen_domains: set[str] = set()

    for item in (shared_result or {}).get("items") or []:
        intersection = item.get("domain_intersection") or {}
        our_info = intersection.get("1") or {}
        competitor_info = intersection.get("2") or {}
        referring_domain = our_info.get("target") or competitor_info.get("target")
        if not referring_domain or referring_domain in seen_domains:
            continue
        seen_domains.add(referring_domain)
        items.append(
            {
                "referring_domain": referring_domain,
                "referring_domain_rank": our_info.get("rank") if our_info.get("rank") is not None else competitor_info.get("rank"),
                "our_backlinks": our_info.get("backlinks"),
                "competitor_backlinks": competitor_info.get("backlinks"),
                "spam_score": our_info.get("backlinks_spam_score")
                if our_info.get("backlinks_spam_score") is not None
                else competitor_info.get("backlinks_spam_score"),
                "gap_type": "shared",
            }
        )

    for item in (missing_result or {}).get("items") or []:
        info = (item.get("domain_intersection") or {}).get("1") or {}
        referring_domain = info.get("target")
        if not referring_domain or referring_domain in seen_domains:
            continue
        seen_domains.add(referring_domain)
        items.append(
            {
                "referring_domain": referring_domain,
                "referring_domain_rank": info.get("rank"),
                "our_backlinks": None,
                "competitor_backlinks": info.get("backlinks"),
                "spam_score": info.get("backlinks_spam_score"),
                "gap_type": "missing",
            }
        )

    for item in (exclusive_result or {}).get("items") or []:
        info = (item.get("domain_intersection") or {}).get("1") or {}
        referring_domain = info.get("target")
        if not referring_domain or referring_domain in seen_domains:
            continue
        seen_domains.add(referring_domain)
        items.append(
            {
                "referring_domain": referring_domain,
                "referring_domain_rank": info.get("rank"),
                "our_backlinks": info.get("backlinks"),
                "competitor_backlinks": None,
                "spam_score": info.get("backlinks_spam_score"),
                "gap_type": "exclusive",
            }
        )

    return items


_ONPAGE_CHECK_SEVERITY: dict[str, tuple[str, str]] = {
    "is_broken": ("Page is broken/unreachable", "critical"),
    "is_4xx_code": ("Page returns a 4xx error", "critical"),
    "is_5xx_code": ("Page returns a 5xx error", "critical"),
    "no_title": ("Missing title tag", "high"),
    "no_h1_tag": ("Missing H1 tag", "high"),
    "no_description": ("Missing meta description", "medium"),
    "duplicate_title_tag": ("Duplicate title tag", "medium"),
    "duplicate_meta_tags": ("Duplicate meta tags", "medium"),
    "low_content_rate": ("Low text-to-HTML content ratio", "medium"),
    "high_loading_time": ("Slow page load time", "medium"),
    "no_image_alt": ("Images missing alt text", "medium"),
    "title_too_long": ("Title tag too long", "low"),
    "title_too_short": ("Title tag too short", "low"),
    "has_misspelling": ("Possible spelling errors", "low"),
    "no_favicon": ("Missing favicon", "low"),
    "has_render_blocking_resources": ("Render-blocking resources present", "low"),
    "no_doctype": ("Missing HTML doctype", "low"),
    "seo_friendly_url": ("URL is not SEO-friendly", "low"),
}


async def fetch_onpage_check(url: str) -> dict | None:
    """Live single-URL on-page audit (SEMrush's "On Page SEO Checker" tool).
    Not persisted — a point-in-time check re-run on demand, same pattern as
    fetch_keyword_gap/fetch_backlink_gap. Returns a dict matching
    OnPageCheckOut, or None if DataForSEO isn't configured / the call
    failed."""
    client = DataForSEO()
    if not client.is_configured():
        return None

    result = _task_result(await client.instant_page(url))
    if not result:
        return None

    meta = result.get("meta") or {}
    content = meta.get("content") or {}
    checks = result.get("checks") or {}

    failed_checks = [
        {"key": key, "label": label, "severity": severity}
        for key, (label, severity) in _ONPAGE_CHECK_SEVERITY.items()
        if checks.get(key)
    ]

    return {
        "url": result.get("url") or url,
        "status_code": result.get("status_code"),
        "onpage_score": result.get("onpage_score"),
        "title": meta.get("title"),
        "title_length": meta.get("title_length"),
        "description": meta.get("description"),
        "description_length": meta.get("description_length"),
        "word_count": content.get("plain_text_word_count"),
        "readability_score": content.get("flesch_kincaid_readability_index"),
        "checks_passed": (len(checks) - len(failed_checks)) if checks else None,
        "checks_total": len(checks) or None,
        "failed_checks": failed_checks,
    }


async def fetch_backlinks(
    website_id: uuid.UUID, root_url: str, db: AsyncSession
) -> list[BacklinkRecord]:
    client = DataForSEO()
    if not client.is_configured():
        return []

    result = _task_result(await client.backlinks(_domain(root_url)))
    items = (result or {}).get("items") or []

    rows: list[BacklinkRecord] = []
    for item in items:
        source_url = item.get("url_from")
        target_url = item.get("url_to")
        if not source_url or not target_url:
            continue

        row = (
            await db.execute(
                select(BacklinkRecord).where(
                    BacklinkRecord.website_id == website_id,
                    BacklinkRecord.source_url == source_url,
                    BacklinkRecord.target_url == target_url,
                )
            )
        ).scalar_one_or_none()
        is_new = row is None
        row = row or BacklinkRecord(
            website_id=website_id, source_url=source_url, target_url=target_url
        )

        row.anchor_text = item.get("anchor")
        row.domain_rating = item.get("domain_from_rank")
        row.is_dofollow = bool(item.get("dofollow", True))

        if is_new:
            db.add(row)
        rows.append(row)

    await db.commit()
    for row in rows:
        await db.refresh(row)
    return rows
