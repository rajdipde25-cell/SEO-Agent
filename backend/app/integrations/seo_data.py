"""Optional SEO / analytics data providers.

These enhance reports and auto-populate Paid/Earned POEM channels WHEN
configured. Each is gated on its credentials via is_configured(); unconfigured
providers are simply reported as available-but-off and never called. OAuth-based
Google/Microsoft products additionally require an authorized token supplied at
call time — the client accepts it rather than embedding an OAuth dance here.
"""

from __future__ import annotations

import base64
import logging

import httpx

from app.integrations.base import Integration, register_integration

logger = logging.getLogger(__name__)


@register_integration
class GoogleSearchConsole(Integration):
    key = "search_console"
    name = "Google Search Console"
    category = "analytics"

    def is_configured(self) -> bool:
        return bool(
            self.settings.google_search_console_client_id
            and self.settings.google_search_console_client_secret
        )

    async def query_search_analytics(self, site_url: str, access_token: str, body: dict) -> dict | None:
        """Query the Search Analytics API. Requires a user-authorized OAuth
        access_token (obtained via the standard Google OAuth flow in the UI)."""
        if not self.is_configured() or not access_token:
            return None
        site = site_url.replace("/", "%2F").replace(":", "%3A")
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(
                    f"https://searchconsole.googleapis.com/webmasters/v3/sites/{site}/searchAnalytics/query",
                    headers={"Authorization": f"Bearer {access_token}"},
                    json=body,
                )
                resp.raise_for_status()
                return resp.json()
        except Exception as exc:
            logger.warning("Search Console query failed: %s", exc)
            return None


@register_integration
class GoogleAnalytics4(Integration):
    key = "ga4"
    name = "Google Analytics 4"
    category = "analytics"

    def is_configured(self) -> bool:
        return bool(
            self.settings.google_analytics_4_client_id
            and self.settings.google_analytics_4_client_secret
        )

    async def run_report(self, property_id: str, access_token: str, body: dict) -> dict | None:
        if not self.is_configured() or not access_token:
            return None
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(
                    f"https://analyticsdata.googleapis.com/v1beta/properties/{property_id}:runReport",
                    headers={"Authorization": f"Bearer {access_token}"},
                    json=body,
                )
                resp.raise_for_status()
                return resp.json()
        except Exception as exc:
            logger.warning("GA4 report failed: %s", exc)
            return None


@register_integration
class BingWebmaster(Integration):
    key = "bing_webmaster"
    name = "Bing Webmaster Tools"
    category = "analytics"

    def is_configured(self) -> bool:
        return bool(self.settings.bing_webmaster_api_key)

    async def get_query_stats(self, site_url: str) -> dict | None:
        if not self.is_configured():
            return None
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.get(
                    "https://ssl.bing.com/webmaster/api.svc/json/GetQueryStats",
                    params={"apikey": self.settings.bing_webmaster_api_key, "siteUrl": site_url},
                )
                resp.raise_for_status()
                return resp.json()
        except Exception as exc:
            logger.warning("Bing Webmaster query failed: %s", exc)
            return None


@register_integration
class DataForSEO(Integration):
    key = "dataforseo"
    name = "DataForSEO"
    category = "seo_data"

    def is_configured(self) -> bool:
        return bool(self.settings.dataforseo_login and self.settings.dataforseo_password)

    def _auth_header(self) -> dict:
        raw = f"{self.settings.dataforseo_login}:{self.settings.dataforseo_password}".encode()
        return {"Authorization": f"Basic {base64.b64encode(raw).decode()}"}

    async def backlinks_summary(self, target: str) -> dict | None:
        if not self.is_configured():
            return None
        try:
            async with httpx.AsyncClient(timeout=45.0) as client:
                resp = await client.post(
                    "https://api.dataforseo.com/v3/backlinks/summary/live",
                    headers=self._auth_header(),
                    json=[{"target": target}],
                )
                resp.raise_for_status()
                return resp.json()
        except Exception as exc:
            logger.warning("DataForSEO backlinks query failed: %s", exc)
            return None

    async def domain_rank_overview(self, target: str) -> dict | None:
        """Domain-level ranking/traffic overview. Note: DataForSEO's actual
        endpoint is domain_rank_overview, not domain_overview."""
        if not self.is_configured():
            return None
        try:
            async with httpx.AsyncClient(timeout=45.0) as client:
                resp = await client.post(
                    "https://api.dataforseo.com/v3/dataforseo_labs/google/domain_rank_overview/live",
                    headers=self._auth_header(),
                    json=[{"target": target}],
                )
                resp.raise_for_status()
                return resp.json()
        except Exception as exc:
            logger.warning("DataForSEO domain rank overview query failed: %s", exc)
            return None

    async def ranked_keywords(self, target: str, limit: int = 100) -> dict | None:
        if not self.is_configured():
            return None
        try:
            async with httpx.AsyncClient(timeout=45.0) as client:
                resp = await client.post(
                    "https://api.dataforseo.com/v3/dataforseo_labs/google/ranked_keywords/live",
                    headers=self._auth_header(),
                    json=[{"target": target, "limit": limit}],
                )
                resp.raise_for_status()
                return resp.json()
        except Exception as exc:
            logger.warning("DataForSEO ranked keywords query failed: %s", exc)
            return None

    async def backlinks(self, target: str, limit: int = 100) -> dict | None:
        """Per-record backlinks. backlinks/summary/live only returns aggregate
        counts, so BacklinkRecord rows are populated from this endpoint instead."""
        if not self.is_configured():
            return None
        try:
            async with httpx.AsyncClient(timeout=45.0) as client:
                resp = await client.post(
                    "https://api.dataforseo.com/v3/backlinks/backlinks/live",
                    headers=self._auth_header(),
                    json=[{"target": target, "limit": limit, "mode": "as_is"}],
                )
                resp.raise_for_status()
                return resp.json()
        except Exception as exc:
            logger.warning("DataForSEO backlinks list query failed: %s", exc)
            return None

    async def domain_intersection(
        self, target1: str, target2: str, intersections: bool = True, limit: int = 200
    ) -> dict | None:
        """Compare two domains' organic keyword sets (SEMrush's "Keyword Gap").

        intersections=True: keywords BOTH target1 and target2 rank for, each
        item carrying first_domain_serp_element / second_domain_serp_element
        so callers can compare positions side by side.
        intersections=False: keywords target2 ranks for that target1 does
        NOT rank for at all — used as the "missing" gap list, where target1
        is our tracked site and target2 is the competitor.
        """
        if not self.is_configured():
            return None
        try:
            async with httpx.AsyncClient(timeout=45.0) as client:
                resp = await client.post(
                    "https://api.dataforseo.com/v3/dataforseo_labs/google/domain_intersection/live",
                    headers=self._auth_header(),
                    json=[
                        {
                            "target1": target1,
                            "target2": target2,
                            "intersections": intersections,
                            "limit": limit,
                        }
                    ],
                )
                resp.raise_for_status()
                return resp.json()
        except Exception as exc:
            logger.warning("DataForSEO domain intersection query failed: %s", exc)
            return None

    async def backlinks_domain_intersection(
        self, targets: dict[str, str], exclude_targets: list[str] | None = None, limit: int = 200
    ) -> dict | None:
        """Referring domains linking to one or more of `targets` (SEMrush's
        "Backlink Gap"). Each numbered key in `targets` (e.g. "1", "2") gets
        its own per-referring-domain metrics in the response, keyed the same
        way. Pass exclude_targets to find link-building opportunities — e.g.
        targets={"1": competitor}, exclude_targets=[us] returns domains
        linking to the competitor but not to us."""
        if not self.is_configured():
            return None
        try:
            async with httpx.AsyncClient(timeout=45.0) as client:
                body: dict = {"targets": targets, "limit": limit}
                if exclude_targets:
                    body["exclude_targets"] = exclude_targets
                resp = await client.post(
                    "https://api.dataforseo.com/v3/backlinks/domain_intersection/live",
                    headers=self._auth_header(),
                    json=[body],
                )
                resp.raise_for_status()
                return resp.json()
        except Exception as exc:
            logger.warning("DataForSEO backlinks domain intersection query failed: %s", exc)
            return None

    async def instant_page(self, url: str) -> dict | None:
        """Live single-page on-page audit (title/meta, checks, content
        metrics, page timing). Fetches and analyzes the URL itself — no
        separate crawl needed."""
        if not self.is_configured():
            return None
        try:
            async with httpx.AsyncClient(timeout=45.0) as client:
                resp = await client.post(
                    "https://api.dataforseo.com/v3/on_page/instant_pages",
                    headers=self._auth_header(),
                    json=[{"url": url}],
                )
                resp.raise_for_status()
                return resp.json()
        except Exception as exc:
            logger.warning("DataForSEO instant page check failed: %s", exc)
            return None


@register_integration
class Ahrefs(Integration):
    key = "ahrefs"
    name = "Ahrefs"
    category = "seo_data"

    def is_configured(self) -> bool:
        return bool(self.settings.ahrefs_api_key)

    async def backlinks_stats(self, target: str) -> dict | None:
        if not self.is_configured():
            return None
        try:
            async with httpx.AsyncClient(timeout=45.0) as client:
                resp = await client.get(
                    "https://api.ahrefs.com/v3/site-explorer/backlinks-stats",
                    headers={"Authorization": f"Bearer {self.settings.ahrefs_api_key}"},
                    params={"target": target, "mode": "domain"},
                )
                resp.raise_for_status()
                return resp.json()
        except Exception as exc:
            logger.warning("Ahrefs query failed: %s", exc)
            return None


@register_integration
class Semrush(Integration):
    key = "semrush"
    name = "Semrush"
    category = "seo_data"

    def is_configured(self) -> bool:
        return bool(self.settings.semrush_api_key)

    async def domain_overview(self, domain: str, database: str = "us") -> str | None:
        if not self.is_configured():
            return None
        try:
            async with httpx.AsyncClient(timeout=45.0) as client:
                resp = await client.get(
                    "https://api.semrush.com/",
                    params={
                        "type": "domain_ranks",
                        "key": self.settings.semrush_api_key,
                        "domain": domain,
                        "database": database,
                    },
                )
                resp.raise_for_status()
                return resp.text  # Semrush returns CSV-like text
        except Exception as exc:
            logger.warning("Semrush query failed: %s", exc)
            return None


@register_integration
class Cloudflare(Integration):
    key = "cloudflare"
    name = "Cloudflare"
    category = "seo_data"

    def is_configured(self) -> bool:
        return bool(self.settings.cloudflare_api_token and self.settings.cloudflare_zone_id)

    async def purge_cache(self) -> dict | None:
        if not self.is_configured():
            return None
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(
                    f"https://api.cloudflare.com/client/v4/zones/{self.settings.cloudflare_zone_id}/purge_cache",
                    headers={"Authorization": f"Bearer {self.settings.cloudflare_api_token}"},
                    json={"purge_everything": True},
                )
                resp.raise_for_status()
                return resp.json()
        except Exception as exc:
            logger.warning("Cloudflare purge failed: %s", exc)
            return None
