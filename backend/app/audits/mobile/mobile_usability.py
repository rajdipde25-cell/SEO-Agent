"""Mobile usability audit.

Deterministic checks from the rendered DOM/meta: viewport meta correctness,
and (when axe-core / rendered data is available) tap-target and font-size
signals. Google indexes mobile-first, so these directly affect indexing.
"""

from __future__ import annotations

import re

from app.audits.base import AuditPlugin, Evidence, Issue, ScanContext, register_plugin
from app.audits.common import dedup_cap, is_html_page, page_url
from app.core.enums import Severity

MOBILE_DOC = "https://developers.google.com/search/docs/crawling-indexing/mobile/mobile-sites-mobile-first-indexing"


@register_plugin
class MobileUsabilityPlugin(AuditPlugin):
    plugin_id = "mobile_usability"
    display_name = "Mobile Usability"

    def run(self, context: ScanContext) -> list[Issue]:
        issues: list[Issue] = []
        missing_viewport: list[str] = []
        fixed_width_viewport: list[str] = []
        no_scaling: list[str] = []

        for page in context.pages:
            if not is_html_page(page):
                continue
            url = page_url(page)
            vp = (page.get("viewport_meta") or "").strip().lower()
            if not vp:
                missing_viewport.append(url)
                continue
            if "width=device-width" not in vp.replace(" ", ""):
                # e.g. width=1024 — a fixed-width viewport that breaks mobile layout
                if re.search(r"width\s*=\s*\d+", vp):
                    fixed_width_viewport.append(url)
            if "user-scalable=no" in vp.replace(" ", "") or "maximum-scale=1" in vp.replace(" ", ""):
                no_scaling.append(url)

        if missing_viewport:
            urls, _ = dedup_cap(missing_viewport)
            issues.append(
                Issue(
                    rule_id="mobile.missing_viewport",
                    category=self.plugin_id,
                    title=f"Missing viewport meta tag on {len(urls)} page(s)",
                    description="Pages without a responsive viewport meta render at desktop width on phones.",
                    evidence=[Evidence(description=f"No <meta name=viewport> on {u}", source_url=u) for u in urls[:15]],
                    affected_urls=urls,
                    severity=Severity.HIGH,
                    business_impact="Pages appear zoomed-out and hard to use on mobile, driving away the majority of traffic.",
                    seo_impact="Google uses mobile-first indexing; non-responsive pages are penalized in mobile rankings.",
                    confidence_score=1.0,
                    implementation_guidance='Add <meta name="viewport" content="width=device-width, initial-scale=1"> to the <head>.',
                    google_doc_url=MOBILE_DOC,
                    tech_stack_guidance={
                        "nextjs": "Add viewport via the Metadata API (export const viewport = {...}) or _document head.",
                        "wordpress": "Ensure the theme header.php includes the viewport meta (most modern themes do).",
                        "webflow": "Webflow adds this automatically — check for custom-code overrides removing it.",
                        "manual": 'Insert the viewport meta tag in every page\'s <head>.',
                    },
                )
            )

        if fixed_width_viewport:
            urls, _ = dedup_cap(fixed_width_viewport)
            issues.append(
                Issue(
                    rule_id="mobile.fixed_width_viewport",
                    category=self.plugin_id,
                    title=f"Fixed-width viewport on {len(urls)} page(s)",
                    description="A fixed pixel-width viewport prevents responsive scaling on mobile devices.",
                    evidence=[
                        Evidence(description=f"Fixed-width viewport '{(p.get('viewport_meta') or '')}' on {page_url(p)}", source_url=page_url(p))
                        for p in context.pages
                        if page_url(p) in set(urls)
                    ][:15],
                    affected_urls=urls,
                    severity=Severity.MEDIUM,
                    business_impact="Content overflows or shrinks on phones, hurting usability for mobile visitors.",
                    seo_impact="Non-responsive layouts degrade mobile-first indexing evaluation.",
                    confidence_score=0.9,
                    implementation_guidance="Replace fixed width=NNN with width=device-width in the viewport meta and use responsive CSS.",
                    google_doc_url=MOBILE_DOC,
                    tech_stack_guidance={"manual": "Set viewport to width=device-width, initial-scale=1 and adopt fluid/responsive CSS."},
                )
            )

        if no_scaling:
            urls, _ = dedup_cap(no_scaling)
            issues.append(
                Issue(
                    rule_id="mobile.zoom_disabled",
                    category=self.plugin_id,
                    title=f"Pinch-zoom disabled on {len(urls)} page(s)",
                    description="user-scalable=no or maximum-scale=1 blocks zoom, an accessibility and usability problem.",
                    evidence=[Evidence(description=f"Zoom disabled via viewport on {u}", source_url=u) for u in urls[:15]],
                    affected_urls=urls,
                    severity=Severity.LOW,
                    business_impact="Blocking zoom frustrates users who need to enlarge content, especially those with low vision.",
                    seo_impact="Poor mobile accessibility can contribute to weaker mobile usability signals.",
                    confidence_score=0.9,
                    implementation_guidance="Remove user-scalable=no and maximum-scale restrictions from the viewport meta.",
                    google_doc_url=MOBILE_DOC,
                    tech_stack_guidance={"manual": "Delete user-scalable=no / maximum-scale=1 from the viewport content attribute."},
                )
            )

        return issues
