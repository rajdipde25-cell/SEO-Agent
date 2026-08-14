"""Core Web Vitals audit.

Uses lab metrics captured by the local Playwright renderer (PageRecord.lighthouse).
IMPORTANT HONESTY NOTE: lab data is a *proxy* for the field (CrUX) data Google
actually uses for the ranking signal, so findings here are capped at confidence
0.75. When a PageSpeed/CrUX integration is configured, the integrations layer
can supply real field data and raise confidence — this plugin reads whatever is
in PageRecord.lighthouse and labels its source.
"""

from __future__ import annotations

from app.audits.base import AuditPlugin, Evidence, Issue, ScanContext, register_plugin
from app.audits.common import dedup_cap, page_url
from app.core.enums import Severity

# Official Google thresholds (good / needs-improvement boundary uses the "good" cap).
LCP_GOOD_MS = 2500
LCP_POOR_MS = 4000
CLS_GOOD = 0.1
CLS_POOR = 0.25
INP_GOOD_MS = 200
INP_POOR_MS = 500
TTFB_GOOD_MS = 800
FCP_GOOD_MS = 1800

CWV_DOC = "https://developers.google.com/search/docs/appearance/core-web-vitals"


@register_plugin
class CoreWebVitalsPlugin(AuditPlugin):
    plugin_id = "core_web_vitals"
    display_name = "Core Web Vitals"

    def run(self, context: ScanContext) -> list[Issue]:
        issues: list[Issue] = []
        lcp_bad: list[tuple[str, float]] = []
        cls_bad: list[tuple[str, float]] = []
        inp_bad: list[tuple[str, float]] = []
        ttfb_bad: list[tuple[str, float]] = []
        source = "local_playwright"

        for page in context.pages:
            lh = page.get("lighthouse") or {}
            if not lh:
                continue
            source = lh.get("source", source)
            url = page_url(page)
            lcp = lh.get("lcp_ms")
            cls = lh.get("cls")
            inp = lh.get("inp_ms")
            ttfb = lh.get("ttfb_ms")
            if lcp is not None and lcp > LCP_GOOD_MS:
                lcp_bad.append((url, lcp))
            if cls is not None and cls > CLS_GOOD:
                cls_bad.append((url, cls))
            if inp is not None and inp > INP_GOOD_MS:
                inp_bad.append((url, inp))
            if ttfb is not None and ttfb > TTFB_GOOD_MS:
                ttfb_bad.append((url, ttfb))

        proxy = (
            f" Measured via {source} lab data, a proxy for Google's field (CrUX) "
            "signal — treat as directional."
        )

        if lcp_bad:
            worst = sorted(lcp_bad, key=lambda t: -t[1])
            urls, trunc = dedup_cap([u for u, _ in worst])
            sev = Severity.HIGH if any(v > LCP_POOR_MS for _, v in worst) else Severity.MEDIUM
            issues.append(
                Issue(
                    rule_id="cwv.lcp_slow",
                    category=self.plugin_id,
                    title=f"Largest Contentful Paint above 2.5s on {len(worst)} page(s)",
                    description=(
                        "LCP measures loading performance; Google's 'good' threshold is "
                        f"2.5s.{proxy}"
                    ),
                    evidence=[
                        Evidence(
                            description=f"LCP {v:.0f}ms at {u}",
                            raw_data={"lcp_ms": v, "threshold_ms": LCP_GOOD_MS},
                            source_url=u,
                        )
                        for u, v in worst[:10]
                    ]
                    + ([Evidence(description=f"...and {len(worst) - 10} more pages")] if len(worst) > 10 else []),
                    affected_urls=urls,
                    severity=sev,
                    business_impact="Slow main-content rendering increases bounce rate and lowers conversions on affected pages.",
                    seo_impact="LCP is part of the Core Web Vitals ranking signal; poor values can suppress rankings, especially on mobile.",
                    confidence_score=0.75,
                    implementation_guidance=(
                        "Optimize the LCP element: preload the hero image/font, serve properly sized "
                        "next-gen images, remove render-blocking CSS/JS, and improve server TTFB."
                    ),
                    google_doc_url=CWV_DOC,
                    tech_stack_guidance={
                        "nextjs": "Use next/image with priority on the LCP image; use next/font; enable streaming/RSC to reduce blocking JS.",
                        "wordpress": "Use a caching plugin + image optimization (WebP), preload the hero image, and defer non-critical scripts.",
                        "shopify": "Preload the hero image in theme.liquid, lazy-load below-the-fold media, and minimize app-injected render-blocking scripts.",
                        "webflow": "Set the hero image to eager loading, compress assets, and limit custom-code scripts in <head>.",
                        "manual": "Add <link rel=preload> for the LCP resource, compress/resize images to WebP/AVIF, and inline critical CSS.",
                    },
                )
            )

        if cls_bad:
            worst = sorted(cls_bad, key=lambda t: -t[1])
            urls, _ = dedup_cap([u for u, _ in worst])
            sev = Severity.HIGH if any(v > CLS_POOR for _, v in worst) else Severity.MEDIUM
            issues.append(
                Issue(
                    rule_id="cwv.cls_high",
                    category=self.plugin_id,
                    title=f"Cumulative Layout Shift above 0.1 on {len(worst)} page(s)",
                    description=f"CLS measures visual stability; Google's 'good' threshold is 0.1.{proxy}",
                    evidence=[
                        Evidence(description=f"CLS {v:.3f} at {u}", raw_data={"cls": v}, source_url=u)
                        for u, v in worst[:10]
                    ],
                    affected_urls=urls,
                    severity=sev,
                    business_impact="Unexpected layout shifts cause misclicks and frustrate users, hurting engagement and trust.",
                    seo_impact="CLS is a Core Web Vitals ranking factor; high values can reduce rankings.",
                    confidence_score=0.75,
                    implementation_guidance=(
                        "Set explicit width/height (or aspect-ratio) on images/embeds, reserve space for ads/"
                        "dynamic content, and avoid inserting content above existing content."
                    ),
                    google_doc_url=CWV_DOC,
                    tech_stack_guidance={
                        "nextjs": "next/image reserves space automatically — provide width/height; avoid layout-shifting client hydration.",
                        "wordpress": "Ensure theme sets image dimensions; audit ad/embed plugins for missing size reservations.",
                        "manual": "Add width/height or CSS aspect-ratio to all media and reserve containers for late-loading content.",
                    },
                )
            )

        if inp_bad:
            worst = sorted(inp_bad, key=lambda t: -t[1])
            urls, _ = dedup_cap([u for u, _ in worst])
            issues.append(
                Issue(
                    rule_id="cwv.inp_slow",
                    category=self.plugin_id,
                    title=f"Interaction to Next Paint above 200ms on {len(worst)} page(s)",
                    description=(
                        "INP measures responsiveness to user input; Google's 'good' threshold is 200ms."
                        f"{proxy} Note: lab INP is especially approximate and should be confirmed with field data."
                    ),
                    evidence=[
                        Evidence(description=f"INP {v:.0f}ms at {u}", raw_data={"inp_ms": v}, source_url=u)
                        for u, v in worst[:10]
                    ],
                    affected_urls=urls,
                    severity=Severity.MEDIUM,
                    business_impact="Sluggish response to taps/clicks makes the site feel broken and drives users away.",
                    seo_impact="INP replaced FID as a Core Web Vitals metric; poor responsiveness can affect rankings.",
                    confidence_score=0.6,
                    implementation_guidance=(
                        "Break up long JavaScript tasks, defer non-critical JS, minimize main-thread work, "
                        "and use web workers for heavy computation."
                    ),
                    google_doc_url=CWV_DOC,
                    tech_stack_guidance={
                        "nextjs": "Reduce client bundle size, use dynamic import() for heavy components, and prefer Server Components.",
                        "manual": "Code-split, defer third-party scripts, and avoid long-running synchronous handlers.",
                    },
                )
            )

        if ttfb_bad:
            worst = sorted(ttfb_bad, key=lambda t: -t[1])
            urls, _ = dedup_cap([u for u, _ in worst])
            issues.append(
                Issue(
                    rule_id="cwv.ttfb_slow",
                    category=self.plugin_id,
                    title=f"Slow server response (TTFB > 800ms) on {len(worst)} page(s)",
                    description=f"TTFB above 800ms delays every other metric.{proxy}",
                    evidence=[
                        Evidence(description=f"TTFB {v:.0f}ms at {u}", raw_data={"ttfb_ms": v}, source_url=u)
                        for u, v in worst[:10]
                    ],
                    affected_urls=urls,
                    severity=Severity.MEDIUM,
                    business_impact="A slow server delays first render across the whole site, compounding every page-speed problem.",
                    seo_impact="High TTFB worsens LCP and can reduce crawl efficiency and rankings.",
                    confidence_score=0.7,
                    implementation_guidance=(
                        "Add server/edge caching and a CDN, optimize database queries, and enable HTTP/2 or HTTP/3."
                    ),
                    google_doc_url="https://web.dev/articles/ttfb",
                    tech_stack_guidance={
                        "nextjs": "Use ISR/SSG where possible, cache fetches, and deploy to an edge runtime/CDN.",
                        "wordpress": "Enable full-page caching (e.g. server-level or a caching plugin) and a CDN.",
                        "manual": "Put a CDN in front, cache responses, and reduce backend processing time.",
                    },
                )
            )

        return issues
