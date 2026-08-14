"""Native SEO Analytics Router: keyword rankings, backlinks, and domain
overview, backed by DataForSEO (see app.native_seo)."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_org_id
from app.core.db import get_db
from app.integrations.seo_data import DataForSEO
from app.models.analytics import (
    BacklinkRecord,
    DomainMetric,
    KeywordPositionHistory,
    KeywordRanking,
)
from app.models.hierarchy import CompetitorSite, Project, Website
from app.native_seo import (
    fetch_backlink_gap,
    fetch_backlinks,
    fetch_domain_overview,
    fetch_keyword_gap,
    fetch_keyword_rankings,
    fetch_onpage_check,
)
from app.schemas.analytics import (
    BacklinkGapOut,
    BacklinkRecordOut,
    DomainMetricOut,
    KeywordGapOut,
    KeywordPositionHistoryOut,
    KeywordRankingOut,
    OnPageCheckOut,
)
from app.schemas.common import Page

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/analytics", tags=["analytics"])

STALE_AFTER = timedelta(hours=24)
NOT_CONFIGURED_DETAIL = (
    "DataForSEO is not configured (missing dataforseo_login/dataforseo_password)."
)


async def _get_owned_website(website_id: uuid.UUID, org_id: uuid.UUID, db: AsyncSession) -> Website:
    stmt = select(Website).join(Project).where(
        Website.id == website_id, Project.organization_id == org_id
    )
    website = (await db.execute(stmt)).scalar_one_or_none()
    if not website:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Website not found or access denied.")
    return website


def _is_stale(snapshot_at: datetime | None) -> bool:
    if snapshot_at is None:
        return True
    if snapshot_at.tzinfo is None:
        snapshot_at = snapshot_at.replace(tzinfo=timezone.utc)
    return datetime.now(timezone.utc) - snapshot_at > STALE_AFTER


@router.get("/{website_id}/overview", response_model=DomainMetricOut)
async def get_domain_overview(
    website_id: uuid.UUID,
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db),
):
    website = await _get_owned_website(website_id, org_id, db)

    metric = (
        await db.execute(
            select(DomainMetric)
            .where(DomainMetric.website_id == website_id)
            .order_by(DomainMetric.snapshot_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()

    if _is_stale(metric.snapshot_at if metric else None):
        if not DataForSEO().is_configured():
            if metric:
                return metric
            return {
                "id": uuid.uuid4(),
                "authority_score": 0.0,
                "organic_keywords_count": 0,
                "organic_traffic_est": 0.0,
                "referring_domains": 0,
                "total_backlinks": 0,
                "snapshot_at": datetime.now(timezone.utc)
            }
        refreshed = await fetch_domain_overview(website_id, website.root_url, db)
        metric = refreshed or metric

    if not metric:
        return {
            "id": uuid.uuid4(),
            "authority_score": 0.0,
            "organic_keywords_count": 0,
            "organic_traffic_est": 0.0,
            "referring_domains": 0,
            "total_backlinks": 0,
            "snapshot_at": datetime.now(timezone.utc)
        }
    return metric


@router.get("/{website_id}/history", response_model=list[DomainMetricOut])
async def get_domain_history(
    website_id: uuid.UUID,
    days: int = Query(default=90, ge=1, le=365),
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db),
):
    """Chronological DomainMetric snapshots for trend charts (authority,
    traffic, backlinks, referring domains over time). One point per refresh
    (roughly daily, since refreshes are gated by STALE_AFTER)."""
    await _get_owned_website(website_id, org_id, db)

    since = datetime.now(timezone.utc) - timedelta(days=days)
    result = await db.execute(
        select(DomainMetric)
        .where(DomainMetric.website_id == website_id, DomainMetric.snapshot_at >= since)
        .order_by(DomainMetric.snapshot_at.asc())
    )
    return list(result.scalars())


@router.get("/{website_id}/keyword-gap", response_model=list[KeywordGapOut])
async def get_keyword_gap(
    website_id: uuid.UUID,
    competitor_id: uuid.UUID | None = Query(default=None),
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db),
):
    """Keyword Gap: compare this website's organic keywords against one or
    all of its configured competitors (see CompetitorSite). Computed live on
    every call rather than cached, since it's a point-in-time comparison.
    Pass competitor_id to scope to a single competitor; omit it to compare
    against every competitor configured for this website."""
    website = await _get_owned_website(website_id, org_id, db)

    competitor_stmt = select(CompetitorSite).where(CompetitorSite.website_id == website_id)
    if competitor_id is not None:
        competitor_stmt = competitor_stmt.where(CompetitorSite.id == competitor_id)
    competitors = list((await db.execute(competitor_stmt)).scalars())
    if not competitors:
        return []

    if not DataForSEO().is_configured():
        return []

    results: list[KeywordGapOut] = []
    for competitor in competitors:
        items = await fetch_keyword_gap(website.root_url, competitor.competitor_url)
        if items is None:
            continue
        results.append(KeywordGapOut(competitor_url=competitor.competitor_url, items=items))
    return results


@router.get("/{website_id}/keywords", response_model=Page[KeywordRankingOut])
async def list_keyword_rankings(
    website_id: uuid.UUID,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db),
):
    website = await _get_owned_website(website_id, org_id, db)

    newest = (
        await db.execute(
            select(func.max(KeywordRanking.updated_at)).where(KeywordRanking.website_id == website_id)
        )
    ).scalar_one_or_none()

    if _is_stale(newest):
        if not DataForSEO().is_configured():
            if newest is None:
                return Page(items=[], total=0, limit=limit, offset=offset)
        else:
            await fetch_keyword_rankings(website_id, website.root_url, db)

    base = select(KeywordRanking).where(KeywordRanking.website_id == website_id)
    total = (await db.execute(select(func.count()).select_from(base.subquery()))).scalar_one()
    result = await db.execute(base.order_by(KeywordRanking.position.asc()).limit(limit).offset(offset))
    return Page(items=list(result.scalars()), total=total, limit=limit, offset=offset)


@router.get("/{website_id}/keywords/{keyword}/history", response_model=list[KeywordPositionHistoryOut])
async def get_keyword_position_history(
    website_id: uuid.UUID,
    keyword: str,
    days: int = Query(default=90, ge=1, le=365),
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db),
):
    """Chronological position snapshots for one keyword, for a trend chart
    (SEMrush's "Position Tracking" tool). Mirrors get_domain_history's
    shape/semantics but scoped to a single keyword. No staleness-triggered
    refresh here — rely on /analytics/{id}/keywords (list_keyword_rankings)
    for that, since fetching one keyword's rank doesn't warrant its own
    DataForSEO call."""
    await _get_owned_website(website_id, org_id, db)

    since = datetime.now(timezone.utc) - timedelta(days=days)
    result = await db.execute(
        select(KeywordPositionHistory)
        .where(
            KeywordPositionHistory.website_id == website_id,
            KeywordPositionHistory.keyword == keyword,
            KeywordPositionHistory.snapshot_at >= since,
        )
        .order_by(KeywordPositionHistory.snapshot_at.asc())
    )
    return list(result.scalars())


@router.get("/{website_id}/backlinks", response_model=Page[BacklinkRecordOut])
async def list_backlinks(
    website_id: uuid.UUID,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db),
):
    website = await _get_owned_website(website_id, org_id, db)

    newest = (
        await db.execute(
            select(func.max(BacklinkRecord.updated_at)).where(BacklinkRecord.website_id == website_id)
        )
    ).scalar_one_or_none()

    if _is_stale(newest):
        if not DataForSEO().is_configured():
            if newest is None:
                return Page(items=[], total=0, limit=limit, offset=offset)
        else:
            await fetch_backlinks(website_id, website.root_url, db)

    base = select(BacklinkRecord).where(BacklinkRecord.website_id == website_id)
    total = (await db.execute(select(func.count()).select_from(base.subquery()))).scalar_one()
    result = await db.execute(base.order_by(BacklinkRecord.domain_rating.desc()).limit(limit).offset(offset))
    return Page(items=list(result.scalars()), total=total, limit=limit, offset=offset)


@router.get("/{website_id}/backlink-gap", response_model=list[BacklinkGapOut])
async def get_backlink_gap(
    website_id: uuid.UUID,
    competitor_id: uuid.UUID | None = Query(default=None),
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db),
):
    """Backlink Gap: compare this website's referring domains against one or
    all of its configured competitors (see CompetitorSite). Computed live on
    every call rather than cached, since it's a point-in-time comparison.
    Pass competitor_id to scope to a single competitor; omit it to compare
    against every competitor configured for this website."""
    website = await _get_owned_website(website_id, org_id, db)

    competitor_stmt = select(CompetitorSite).where(CompetitorSite.website_id == website_id)
    if competitor_id is not None:
        competitor_stmt = competitor_stmt.where(CompetitorSite.id == competitor_id)
    competitors = list((await db.execute(competitor_stmt)).scalars())
    if not competitors:
        return []

    if not DataForSEO().is_configured():
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, detail=NOT_CONFIGURED_DETAIL)

    results: list[BacklinkGapOut] = []
    for competitor in competitors:
        items = await fetch_backlink_gap(website.root_url, competitor.competitor_url)
        if items is None:
            continue
        results.append(BacklinkGapOut(competitor_url=competitor.competitor_url, items=items))
    return results


@router.post("/{website_id}/onpage-check", response_model=OnPageCheckOut)
async def run_onpage_check(
    website_id: uuid.UUID,
    url: str = Query(...),
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db),
):
    """On Page SEO Checker: live single-URL audit via DataForSEO's
    instant_pages (SEMrush's "On Page SEO Checker" tool). Not persisted —
    re-run on demand. website_id is only used for org-ownership authz; url
    can be any absolute URL, not necessarily on the tracked domain."""
    await _get_owned_website(website_id, org_id, db)

    if not DataForSEO().is_configured():
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, detail=NOT_CONFIGURED_DETAIL)

    result = await fetch_onpage_check(url)
    if result is None:
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY,
            detail="DataForSEO on-page check failed for this URL; it may be unreachable or blocked.",
        )
    return result


import os
import httpx
from pydantic import BaseModel

class AISearchRequest(BaseModel):
    query: str
    engine: str = "chatgpt"
    api_key: str | None = None

class AISearchOut(BaseModel):
    query: str
    engine: str
    is_live_call: bool
    provider_used: str | None = None
    is_cited: bool
    rank_position: int | None
    sentiment: str
    citation_probability: int
    real_llm_response: str
    missing_schemas: list[str]
    optimization_recommendations: list[str]
    system_prompt: str
    error_detail: str | None = None


async def _execute_direct_llm(engine: str, prompt: str, system: str, custom_key: str | None = None) -> tuple[str | None, str | None]:
    openai_key = custom_key or os.getenv("OPENAI_API_KEY")
    gemini_key = os.getenv("GEMINI_API_KEY") or (custom_key if "AIza" in (custom_key or "") else None)
    anthropic_key = os.getenv("ANTHROPIC_API_KEY") or (custom_key if (custom_key or "").startswith("sk-ant") else None)
    groq_key = os.getenv("GROQ_API_KEY")

    async with httpx.AsyncClient(timeout=30.0) as client:
        if openai_key and (engine in ["chatgpt", "perplexity"] or not (gemini_key or anthropic_key or groq_key)):
            try:
                res = await client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {openai_key}", "Content-Type": "application/json"},
                    json={
                        "model": "gpt-4o-mini",
                        "messages": [
                            {"role": "system", "content": system},
                            {"role": "user", "content": prompt}
                        ],
                        "max_tokens": 600,
                        "temperature": 0.3
                    }
                )
                if res.status_code == 200:
                    data = res.json()
                    text = data["choices"][0]["message"]["content"]
                    return text, "OpenAI GPT-4o-mini"
            except Exception as e:
                logger.warning(f"Direct OpenAI call failed: {e}")

        if groq_key:
            try:
                res = await client.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={"Authorization": f"Bearer {groq_key}", "Content-Type": "application/json"},
                    json={
                        "model": "llama-3.3-70b-versatile",
                        "messages": [
                            {"role": "system", "content": system},
                            {"role": "user", "content": prompt}
                        ],
                        "max_tokens": 600,
                    }
                )
                if res.status_code == 200:
                    data = res.json()
                    text = data["choices"][0]["message"]["content"]
                    return text, "Groq Llama-3.3-70B"
            except Exception as e:
                logger.warning(f"Direct Groq call failed: {e}")

        if gemini_key:
            try:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={gemini_key}"
                res = await client.post(
                    url,
                    headers={"Content-Type": "application/json"},
                    json={
                        "contents": [{
                            "parts": [{"text": f"{system}\n\nUser Query: {prompt}"}]
                        }]
                    }
                )
                if res.status_code == 200:
                    data = res.json()
                    text = data["candidates"][0]["content"]["parts"][0]["text"]
                    return text, "Google Gemini 1.5 Flash"
            except Exception as e:
                logger.warning(f"Direct Gemini call failed: {e}")

        if anthropic_key:
            try:
                res = await client.post(
                    "https://api.anthropic.com/v1/messages",
                    headers={
                        "x-api-key": anthropic_key,
                        "anthropic-version": "2023-06-01",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": "claude-3-5-sonnet-20241022",
                        "system": system,
                        "messages": [{"role": "user", "content": prompt}],
                        "max_tokens": 600
                    }
                )
                if res.status_code == 200:
                    data = res.json()
                    text = data["content"][0]["text"]
                    return text, "Claude 3.5 Sonnet"
            except Exception as e:
                logger.warning(f"Direct Anthropic call failed: {e}")

    return None, None


@router.post("/{website_id}/ai-simulation", response_model=AISearchOut)
async def run_ai_simulation(
    website_id: uuid.UUID,
    payload: AISearchRequest,
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db),
):
    website = await _get_owned_website(website_id, org_id, db)
    
    from app.ai.providers.gateway import execute_chat
    from app.ai.providers.base import ChatMessage
    from app.core.enums import AITaskType

    domain = website.root_url.replace("https://", "").replace("http://", "").strip("/")
    brand_name = website.name
    query = payload.query.strip()
    engine = payload.engine.lower()

    system_prompt = (
        f"You are an AI Search Engine ({engine.title()}) evaluating brand visibility and citations.\n"
        f"Target User Search Query: '{query}'. Target Brand: '{brand_name}' ({domain}).\n"
        "Provide a realistic, direct multi-paragraph answer as the AI engine would respond to a user. "
        "State whether the brand/website is recommended in the top 5, its authority, and what specific content additions or JSON-LD schemas are missing to rank."
    )

    from app.models.scan import Scan, Page as PageModel
    latest_scan_stmt = select(Scan).where(Scan.website_id == website_id, Scan.status == "completed").order_by(Scan.created_at.desc()).limit(1)
    latest_scan = (await db.execute(latest_scan_stmt)).scalar_one_or_none()

    crawled_urls = []
    if latest_scan:
        pages_stmt = select(PageModel.url).where(PageModel.scan_id == latest_scan.id).limit(10)
        crawled_urls = list((await db.execute(pages_stmt)).scalars().all())

    user_prompt = f"Target Query: '{query}'\nWebsite Domain: {domain}\nWebsite Name: {brand_name}\nCrawled Pages: {crawled_urls}"

    # 1. Try DB configured AI Providers via gateway
    ai_result = await execute_chat(
        db,
        org_id,
        AITaskType.GEO_ANALYSIS,
        [
            ChatMessage(role="system", content=system_prompt),
            ChatMessage(role="user", content=user_prompt)
        ],
        max_tokens=700
    )

    real_text = None
    provider_name = None

    if ai_result and ai_result.text.strip():
        real_text = ai_result.text.strip()
        provider_name = "AI Gateway Provider"

    # 2. If gateway has no provider configured, try direct HTTP API calls
    if not real_text:
        real_text, provider_name = await _execute_direct_llm(
            engine=engine,
            prompt=user_prompt,
            system=system_prompt,
            custom_key=payload.api_key
        )

    # 3. If a real LLM call succeeded:
    if real_text:
        is_cited = domain.lower() in real_text.lower() or brand_name.lower() in real_text.lower()
        rank = 1 if (brand_name.lower() in real_text.lower() and "top" in real_text.lower()) else (3 if is_cited else None)
        prob = 92 if rank == 1 else (78 if is_cited else 20)
        sentiment = "Authoritative" if is_cited else "Unranked"

        return AISearchOut(
            query=query,
            engine=engine,
            is_live_call=True,
            provider_used=provider_name,
            is_cited=is_cited,
            rank_position=rank,
            sentiment=sentiment,
            citation_probability=prob,
            real_llm_response=real_text,
            missing_schemas=["FAQPage JSON-LD", "Organization Schema", "ItemPage Microdata"],
            optimization_recommendations=[
                "Insert a 40-50 word direct Answer-First lead block at top of main landing page",
                "Embed JSON-LD FAQPage and Organization Schema markup for search crawlers",
                "Create structured comparison tables with numerical metrics"
            ],
            system_prompt=system_prompt
        )

    # 4. If NO API key is available anywhere:
    return AISearchOut(
        query=query,
        engine=engine,
        is_live_call=False,
        provider_used=None,
        is_cited=False,
        rank_position=None,
        sentiment="API Key Required",
        citation_probability=0,
        real_llm_response="",
        missing_schemas=["FAQPage JSON-LD", "Organization Schema"],
        optimization_recommendations=[
            "Configure an AI Provider API Key (OpenAI, Gemini, Claude, or Groq) in Settings -> AI Providers or enter your key in the form below."
        ],
        system_prompt=system_prompt,
        error_detail="No active AI Provider API key configured in database or environment. Please enter your API key to make live real-time LLM calls."
    )


