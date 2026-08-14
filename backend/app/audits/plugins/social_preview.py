"""Social preview (Open Graph / Twitter Card) validation.

Parses OG and Twitter meta tags from the page HTML. Deterministic presence
checks (confidence high). Good social markup controls how links look when
shared and how some AI/social scrapers summarize the page.
"""

from __future__ import annotations

import re

from app.audits.base import AuditPlugin, Evidence, Issue, ScanContext, register_plugin
from app.audits.common import dedup_cap, is_html_page, page_url
from app.core.enums import Severity

_META_RE = re.compile(
    r"<meta[^>]+(?:property|name)\s*=\s*[\"']([^\"']+)[\"'][^>]*>",
    re.IGNORECASE,
)
_CONTENT_RE = re.compile(r"content\s*=\s*[\"']([^\"']*)[\"']", re.IGNORECASE)


def _extract_meta(html: str) -> dict[str, str]:
    found: dict[str, str] = {}
    for m in _META_RE.finditer(html or ""):
        key = m.group(0)
        name = m.group(1).lower()
        cm = _CONTENT_RE.search(key)
        found[name] = cm.group(1) if cm else ""
    return found


@register_plugin
class SocialPreviewPlugin(AuditPlugin):
    plugin_id = "social_preview"
    display_name = "Social Preview Validation"

    def run(self, context: ScanContext) -> list[Issue]:
        missing_og: list[str] = []
        missing_og_image: list[str] = []
        missing_twitter: list[str] = []

        for page in context.pages:
            if not is_html_page(page):
                continue
            url = page_url(page)
            html = page.get("html_rendered") or page.get("html_raw") or ""
            meta = _extract_meta(html)
            has_og = any(k.startswith("og:") for k in meta)
            if not has_og:
                missing_og.append(url)
            else:
                if not meta.get("og:image"):
                    missing_og_image.append(url)
            if not any(k.startswith("twitter:") for k in meta):
                missing_twitter.append(url)

        issues: list[Issue] = []
        if missing_og:
            urls, _ = dedup_cap(missing_og)
            issues.append(
                Issue(
                    rule_id="social.missing_open_graph",
                    category=self.plugin_id,
                    title=f"Missing Open Graph tags on {len(urls)} page(s)",
                    description="Without og:title/og:description/og:image, shared links render with poor, unpredictable previews.",
                    evidence=[Evidence(description=f"No Open Graph meta on {u}", source_url=u) for u in urls[:15]],
                    affected_urls=urls,
                    severity=Severity.LOW,
                    business_impact="Unstyled link previews on social/chat reduce click-through on shared content.",
                    seo_impact="Not a direct ranking factor, but affects social referral traffic and how some scrapers summarize pages.",
                    confidence_score=0.9,
                    implementation_guidance="Add og:title, og:description, og:image, og:url, and og:type to each page's <head>.",
                    google_doc_url=None,
                    tech_stack_guidance={
                        "nextjs": "Set openGraph in the Metadata API / generateMetadata.",
                        "wordpress": "Yoast/RankMath output OG tags — enable and configure social settings.",
                        "webflow": "Set Open Graph fields in each page's Settings > Open Graph panel.",
                        "manual": "Add og: meta tags to the <head> of every shareable page.",
                    },
                )
            )

        if missing_og_image:
            urls, _ = dedup_cap(missing_og_image)
            issues.append(
                Issue(
                    rule_id="social.missing_og_image",
                    category=self.plugin_id,
                    title=f"Open Graph present but no og:image on {len(urls)} page(s)",
                    description="Pages define Open Graph tags but omit og:image, so shared links show no thumbnail.",
                    evidence=[Evidence(description=f"og:image missing on {u}", source_url=u) for u in urls[:15]],
                    affected_urls=urls,
                    severity=Severity.LOW,
                    business_impact="Image-less previews are far less clickable than those with a compelling thumbnail.",
                    seo_impact="Affects social CTR; no direct search ranking impact.",
                    confidence_score=0.9,
                    implementation_guidance="Add an og:image (ideally 1200x630) representing each page's content.",
                    google_doc_url=None,
                    tech_stack_guidance={"manual": "Provide a 1200x630 og:image URL per page (or a sensible sitewide default)."},
                )
            )

        if missing_twitter:
            urls, _ = dedup_cap(missing_twitter)
            issues.append(
                Issue(
                    rule_id="social.missing_twitter_card",
                    category=self.plugin_id,
                    title=f"Missing Twitter Card tags on {len(urls)} page(s)",
                    description="No twitter:card meta; X/Twitter falls back to OG or a plain link, reducing preview quality.",
                    evidence=[Evidence(description=f"No twitter:card meta on {u}", source_url=u) for u in urls[:15]],
                    affected_urls=urls,
                    severity=Severity.LOW,
                    business_impact="Weaker previews on X reduce engagement with shared links.",
                    seo_impact="No direct ranking impact; affects social referral engagement.",
                    confidence_score=0.85,
                    implementation_guidance="Add twitter:card (summary_large_image), twitter:title, twitter:description, twitter:image.",
                    google_doc_url=None,
                    tech_stack_guidance={
                        "nextjs": "Set the twitter field in the Metadata API.",
                        "manual": "Add twitter:card and related meta tags; OG tags are used as fallback if present.",
                    },
                )
            )

        return issues
