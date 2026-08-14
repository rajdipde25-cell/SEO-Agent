"""Lightweight, Wappalyzer-style tech-stack fingerprinting.

Consumes already-crawled `PageRecord`s (normally just the homepage, but a
list is accepted so callers can pass a couple of pages for stronger
signal) and produces the `{"primary": TechStack, "signals": [...],
"confidence": float}` payload that feeds `ScanContext.tech_stack` /
`tech_stack_signals`.

`signals` is evidence, not decoration: downstream `Issue.tech_stack_guidance`
selection and any human review of a detection rely on being able to see
*why* we called a site Next.js/WordPress/etc. Every signal string should be
concrete and independently checkable (e.g. quote the exact marker found).
"""

from __future__ import annotations

import re
from typing import Any, TypedDict

from app.core.enums import TechStack

# Detection is intentionally deterministic and regex/substring based rather
# than a full HTML parse — it only needs to look at raw/rendered HTML text
# and response headers, and simple substring checks are both fast and
# transparent (easy to state as an evidence string).


class TechStackDetection(TypedDict):
    primary: TechStack
    signals: list[str]
    confidence: float


class _Signal(TypedDict):
    tech: TechStack
    text: str
    weight: float


def detect_tech_stack(pages: dict | list[dict]) -> TechStackDetection:
    """Detect the primary tech stack from one or more `PageRecord`s.

    Accepts a single PageRecord dict or a list of them (e.g. homepage plus a
    couple of interior pages) — signals are pooled across all pages passed
    in and scored per-technology, with the highest-scoring technology (above
    a minimum threshold) winning as `primary`.
    """
    page_list: list[dict] = [pages] if isinstance(pages, dict) else list(pages)

    signals: list[_Signal] = []
    for page in page_list:
        signals.extend(_detect_from_page(page))

    if not signals:
        return {"primary": TechStack.UNKNOWN, "signals": [], "confidence": 0.0}

    scores: dict[TechStack, float] = {}
    evidence_by_tech: dict[TechStack, list[str]] = {}
    for signal in signals:
        scores[signal["tech"]] = scores.get(signal["tech"], 0.0) + signal["weight"]
        evidence_by_tech.setdefault(signal["tech"], []).append(signal["text"])

    primary = max(scores, key=lambda tech: scores[tech])
    all_signal_texts = [s["text"] for s in signals]

    if primary is TechStack.STATIC_HTML:
        # This is the "no framework markers at all" fallback signal from
        # _detect_from_page — a real (if low-confidence) classification,
        # not the same as UNKNOWN (which means the signals were too weak/
        # contradictory to call anything, including static_html).
        return {"primary": TechStack.STATIC_HTML, "signals": all_signal_texts, "confidence": 0.3}

    top_score = scores[primary]

    # Normalize to a 0-1 confidence: more independent corroborating signals
    # (and heavier/more-specific ones) push confidence up, but we cap it —
    # this is still a heuristic fingerprint, not a verified fact.
    confidence = min(0.95, 0.4 + 0.15 * len(evidence_by_tech[primary]))
    if top_score < 0.3:
        # No individual signal was even moderately confident on its own.
        return {
            "primary": TechStack.UNKNOWN,
            "signals": all_signal_texts,
            "confidence": 0.1,
        }

    return {"primary": primary, "signals": all_signal_texts, "confidence": round(confidence, 2)}


def _detect_from_page(page: dict) -> list[_Signal]:
    html = (page.get("html_rendered") or page.get("html_raw") or "") or ""
    headers: dict[str, str] = {k.lower(): v for k, v in (page.get("headers") or {}).items()}
    internal_links = page.get("internal_links") or []
    images = page.get("images") or []
    all_srcs = [link.get("href", "") for link in internal_links] + [
        img.get("src", "") for img in images
    ]

    signals: list[_Signal] = []

    signals.extend(_check_nextjs(html, all_srcs))
    signals.extend(_check_react(html))
    signals.extend(_check_wordpress(html, all_srcs))
    signals.extend(_check_shopify(html, headers))
    signals.extend(_check_webflow(html, all_srcs))
    signals.extend(_check_vue_nuxt(html))
    signals.extend(_check_angular(html))

    if not signals and html.strip():
        signals.append(
            {
                "tech": TechStack.STATIC_HTML,
                "text": "No framework-specific markers found; page appears to be static/plain HTML.",
                "weight": 0.2,
            }
        )

    return signals


def _check_nextjs(html: str, srcs: list[str]) -> list[_Signal]:
    signals: list[_Signal] = []
    if "__NEXT_DATA__" in html:
        signals.append(
            {"tech": TechStack.NEXTJS, "text": "Found __NEXT_DATA__ script tag.", "weight": 0.6}
        )
    if any("_next/static" in src for src in srcs) or "_next/static" in html:
        signals.append(
            {
                "tech": TechStack.NEXTJS,
                "text": "Found asset path containing '_next/static'.",
                "weight": 0.5,
            }
        )
    if re.search(r'id=["\']__next["\']', html):
        signals.append(
            {"tech": TechStack.NEXTJS, "text": "Found root element with id=\"__next\".", "weight": 0.3}
        )
    return signals


def _check_react(html: str) -> list[_Signal]:
    signals: list[_Signal] = []
    if "react-dom" in html:
        signals.append(
            {"tech": TechStack.REACT, "text": "Found 'react-dom' referenced in page scripts.", "weight": 0.4}
        )
    if re.search(r'data-reactroot|data-reactid', html):
        signals.append(
            {
                "tech": TechStack.REACT,
                "text": "Found React marker attribute (data-reactroot/data-reactid).",
                "weight": 0.5,
            }
        )
    return signals


def _check_wordpress(html: str, srcs: list[str]) -> list[_Signal]:
    signals: list[_Signal] = []
    if any("wp-content" in src for src in srcs) or "wp-content" in html:
        signals.append(
            {"tech": TechStack.WORDPRESS, "text": "Found asset path containing 'wp-content'.", "weight": 0.6}
        )
    if any("wp-includes" in src for src in srcs) or "wp-includes" in html:
        signals.append(
            {"tech": TechStack.WORDPRESS, "text": "Found asset path containing 'wp-includes'.", "weight": 0.5}
        )
    if "wp-json" in html:
        signals.append(
            {"tech": TechStack.WORDPRESS, "text": "Found reference to the 'wp-json' REST API endpoint.", "weight": 0.4}
        )
    generator_match = re.search(
        r'<meta[^>]+name=["\']generator["\'][^>]+content=["\']([^"\']*WordPress[^"\']*)["\']',
        html,
        re.IGNORECASE,
    )
    if generator_match:
        signals.append(
            {
                "tech": TechStack.WORDPRESS,
                "text": f"Found <meta name=\"generator\"> tag: \"{generator_match.group(1)}\".",
                "weight": 0.7,
            }
        )
    return signals


def _check_shopify(html: str, headers: dict[str, str]) -> list[_Signal]:
    signals: list[_Signal] = []
    if "cdn.shopify.com" in html:
        signals.append(
            {"tech": TechStack.SHOPIFY, "text": "Found asset reference to 'cdn.shopify.com'.", "weight": 0.6}
        )
    if "Shopify.theme" in html or "Shopify.shop" in html:
        signals.append(
            {"tech": TechStack.SHOPIFY, "text": "Found 'Shopify.theme'/'Shopify.shop' JS global.", "weight": 0.6}
        )
    if "x-shopid" in headers:
        signals.append(
            {
                "tech": TechStack.SHOPIFY,
                "text": f"Found 'X-ShopId' response header: \"{headers['x-shopid']}\".",
                "weight": 0.8,
            }
        )
    if headers.get("x-powered-by", "").lower() == "shopify" or "shopify" in headers.get("server", "").lower():
        signals.append(
            {"tech": TechStack.SHOPIFY, "text": "Found 'Shopify' in server/X-Powered-By response header.", "weight": 0.5}
        )
    return signals


def _check_webflow(html: str, srcs: list[str]) -> list[_Signal]:
    signals: list[_Signal] = []
    if any("assets.website-files.com" in src for src in srcs) or "assets.website-files.com" in html:
        signals.append(
            {
                "tech": TechStack.WEBFLOW,
                "text": "Found asset reference to 'assets.website-files.com'.",
                "weight": 0.6,
            }
        )
    if "data-wf-site" in html:
        signals.append(
            {"tech": TechStack.WEBFLOW, "text": "Found 'data-wf-site' attribute.", "weight": 0.6}
        )
    if "data-wf-page" in html:
        signals.append(
            {"tech": TechStack.WEBFLOW, "text": "Found 'data-wf-page' attribute.", "weight": 0.4}
        )
    return signals


def _check_vue_nuxt(html: str) -> list[_Signal]:
    signals: list[_Signal] = []
    if "__NUXT__" in html:
        signals.append(
            {"tech": TechStack.VUE_NUXT, "text": "Found __NUXT__ global variable.", "weight": 0.7}
        )
    if re.search(r'data-v-[0-9a-f]{6,}', html):
        signals.append(
            {"tech": TechStack.VUE_NUXT, "text": "Found Vue scoped-style attribute (data-v-*).", "weight": 0.4}
        )
    return signals


def _check_angular(html: str) -> list[_Signal]:
    signals: list[_Signal] = []
    if re.search(r'ng-version=["\'][^"\']*["\']', html):
        match = re.search(r'ng-version=["\']([^"\']*)["\']', html)
        version = match.group(1) if match else "unknown"
        signals.append(
            {"tech": TechStack.ANGULAR, "text": f"Found ng-version attribute (Angular {version}).", "weight": 0.7}
        )
    return signals
