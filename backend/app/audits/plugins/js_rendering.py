"""JavaScript-rendering audit.

Compares the raw (pre-JS) HTML against the Playwright-rendered HTML. Content
that exists ONLY after JS execution is a risk: it's invisible to non-rendering
consumers (some crawlers, social scrapers, AI answer engines) and delays
Google's two-wave indexing. Observable via html_raw vs html_rendered, so
confidence is moderate-high (0.7).
"""

from __future__ import annotations

import re

from app.audits.base import AuditPlugin, Evidence, Issue, ScanContext, register_plugin
from app.audits.common import dedup_cap, page_url
from app.core.enums import Severity

_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"\s+")


def _visible_len(html: str) -> int:
    if not html:
        return 0
    text = _TAG_RE.sub(" ", html)
    return len(_WS_RE.sub(" ", text).strip())


@register_plugin
class JsRenderingPlugin(AuditPlugin):
    plugin_id = "js_rendering"
    display_name = "JavaScript Rendering"

    def run(self, context: ScanContext) -> list[Issue]:
        content_dependent: list[tuple[str, int, int]] = []   # url, raw_len, rendered_len
        title_dependent: list[str] = []

        for page in context.pages:
            raw = page.get("html_raw") or ""
            rendered = page.get("html_rendered")
            if not rendered or not page.get("rendered"):
                continue  # nothing to compare
            url = page_url(page)
            raw_len = _visible_len(raw)
            rendered_len = _visible_len(rendered)
            # Content-dependency: rendered has substantially more visible text than raw.
            if rendered_len > 200 and raw_len < rendered_len * 0.35:
                content_dependent.append((url, raw_len, rendered_len))
            # Title only appears after render
            if not page.get("title") and "<title" not in raw.lower():
                title_dependent.append(url)

        issues: list[Issue] = []
        if content_dependent:
            urls, _ = dedup_cap([c[0] for c in content_dependent])
            issues.append(
                Issue(
                    rule_id="jsrender.content_requires_js",
                    category=self.plugin_id,
                    title=f"Main content depends on JavaScript on {len(urls)} page(s)",
                    description=(
                        "The raw HTML contained far less visible text than the JS-rendered HTML, meaning primary "
                        "content is client-rendered. This is a heuristic based on raw-vs-rendered text volume."
                    ),
                    evidence=[
                        Evidence(
                            description=f"Raw {rl} chars vs rendered {rd} chars of visible text at {u}",
                            raw_data={"raw_len": rl, "rendered_len": rd},
                            source_url=u,
                        )
                        for u, rl, rd in sorted(content_dependent, key=lambda t: t[1])[:12]
                    ],
                    affected_urls=urls,
                    severity=Severity.MEDIUM,
                    business_impact="Content invisible without JS may not appear in social previews or AI answer engines, reducing reach.",
                    seo_impact="Google renders JS in a second wave (delaying indexing), and non-rendering crawlers/scrapers may miss the content entirely.",
                    confidence_score=0.7,
                    implementation_guidance="Server-render or statically generate primary content so it exists in the initial HTML response.",
                    google_doc_url="https://developers.google.com/search/docs/crawling-indexing/javascript/javascript-seo-basics",
                    tech_stack_guidance={
                        "nextjs": "Use Server Components / SSR / SSG (getStaticProps, generateStaticParams) so content is in the initial HTML.",
                        "react": "Adopt SSR (e.g. via a framework) or prerendering for content-critical routes.",
                        "vue_nuxt": "Use Nuxt SSR/SSG rather than pure client-side rendering for content pages.",
                        "manual": "Render meaningful content server-side; reserve client JS for enhancement, not core content.",
                    },
                )
            )

        if title_dependent:
            urls, _ = dedup_cap(title_dependent)
            issues.append(
                Issue(
                    rule_id="jsrender.title_requires_js",
                    category=self.plugin_id,
                    title=f"Page title set only via JavaScript on {len(urls)} page(s)",
                    description="No <title> was present in the raw HTML; it appears to be set client-side after render.",
                    evidence=[Evidence(description=f"No raw <title> on {u}", source_url=u) for u in urls[:12]],
                    affected_urls=urls,
                    severity=Severity.MEDIUM,
                    business_impact="Missing server-side titles produce poor social/link previews and weak initial listings.",
                    seo_impact="Titles absent from the initial HTML may be missed or delayed by crawlers and scrapers.",
                    confidence_score=0.7,
                    implementation_guidance="Emit the <title> in the server response (SSR/SSG) rather than setting it with client JS.",
                    google_doc_url="https://developers.google.com/search/docs/crawling-indexing/javascript/javascript-seo-basics",
                    tech_stack_guidance={
                        "nextjs": "Set titles via the Metadata API / generateMetadata so they're server-rendered.",
                        "manual": "Include <title> in the HTML the server returns for every route.",
                    },
                )
            )

        return issues
