"""PageSpeed Insights + Chrome UX Report integrations.

Real HTTP clients against Google's public APIs, gated on an API key. When a key
is present the CWV plugin/engine can call these to obtain FIELD data (CrUX) or
a full Lighthouse run (PSI), which is stronger than local lab data. When no key
is present, `is_configured()` is False and callers use local Playwright metrics.
"""

from __future__ import annotations

import logging

from app.core.http_client import get_http_client
from app.integrations.base import Integration, register_integration

logger = logging.getLogger(__name__)

PSI_ENDPOINT = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"
CRUX_ENDPOINT = "https://chromeuxreport.googleapis.com/v1/records:queryRecord"


@register_integration
class PageSpeedInsights(Integration):
    key = "pagespeed"
    name = "Google PageSpeed Insights"
    category = "performance"

    def is_configured(self) -> bool:
        return bool(self.settings.google_pagespeed_api_key)

    async def fetch(self, url: str, strategy: str = "mobile") -> dict | None:
        if not self.is_configured():
            return None
        params = {
            "url": url,
            "key": self.settings.google_pagespeed_api_key,
            "strategy": strategy,
            "category": "performance",
        }
        try:
            client = get_http_client()
            resp = await client.get(PSI_ENDPOINT, params=params, timeout=60.0)
            resp.raise_for_status()
            data = resp.json()
        except Exception as exc:
            logger.warning("PageSpeed Insights fetch failed for %s: %s", url, exc)
            return None
        # Normalize into our lighthouse-metrics shape.
        audits = (data.get("lighthouseResult") or {}).get("audits", {})
        def _num(audit_id: str) -> float | None:
            v = audits.get(audit_id, {}).get("numericValue")
            return float(v) if v is not None else None
        return {
            "lcp_ms": _num("largest-contentful-paint"),
            "cls": _num("cumulative-layout-shift"),
            "inp_ms": _num("interactive"),
            "fcp_ms": _num("first-contentful-paint"),
            "ttfb_ms": _num("server-response-time"),
            "total_blocking_time_ms": _num("total-blocking-time"),
            "speed_index_ms": _num("speed-index"),
            "source": "pagespeed_api",
        }


@register_integration
class ChromeUXReport(Integration):
    key = "crux"
    name = "Chrome UX Report (CrUX)"
    category = "performance"

    def is_configured(self) -> bool:
        return bool(self.settings.google_crux_api_key)

    async def fetch(self, url: str, form_factor: str = "PHONE") -> dict | None:
        if not self.is_configured():
            return None
        payload = {"url": url, "formFactor": form_factor}
        try:
            client = get_http_client()
            resp = await client.post(
                CRUX_ENDPOINT, params={"key": self.settings.google_crux_api_key}, json=payload, timeout=30.0
            )
            if resp.status_code == 404:
                return None  # no field data for this URL (normal)
            resp.raise_for_status()
            data = resp.json()
        except Exception as exc:
            logger.warning("CrUX fetch failed for %s: %s", url, exc)
            return None
        metrics = (data.get("record") or {}).get("metrics", {})
        def _p75(metric: str) -> float | None:
            m = metrics.get(metric, {})
            v = m.get("percentiles", {}).get("p75")
            return float(v) if v is not None else None
        return {
            "lcp_ms": _p75("largest_contentful_paint"),
            "cls": _p75("cumulative_layout_shift"),
            "inp_ms": _p75("interaction_to_next_paint"),
            "ttfb_ms": _p75("experimental_time_to_first_byte"),
            "source": "crux_field_data",
        }
