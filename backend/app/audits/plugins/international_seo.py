"""International SEO audit.

Checks the html lang attribute and hreflang annotations. Honest limitation:
hreflang lives in <link rel="alternate" hreflang> / HTTP headers / sitemaps.
We parse hreflang links from the page HTML where present; when a site has no
such markup at all we can only surface the missing-lang signal, not validate
return-tags. Findings are scoped to what is observable.
"""

from __future__ import annotations

import re

from app.audits.base import AuditPlugin, Evidence, Issue, ScanContext, register_plugin
from app.audits.common import dedup_cap, is_html_page, page_url
from app.core.enums import Severity

_HREFLANG_RE = re.compile(
    r"<link[^>]+rel=[\"']alternate[\"'][^>]+hreflang=[\"']([^\"']+)[\"'][^>]*href=[\"']([^\"']+)[\"']",
    re.IGNORECASE,
)
INTL_DOC = "https://developers.google.com/search/docs/specialty/international/localized-versions"


@register_plugin
class InternationalSeoPlugin(AuditPlugin):
    plugin_id = "international_seo"
    display_name = "International SEO"

    def run(self, context: ScanContext) -> list[Issue]:
        missing_lang: list[str] = []
        hreflang_pages: list[str] = []
        hreflang_missing_xdefault: list[str] = []
        invalid_hreflang: list[tuple[str, str]] = []

        for page in context.pages:
            if not is_html_page(page):
                continue
            url = page_url(page)
            lang = (page.get("lang") or "").strip()
            if not lang:
                missing_lang.append(url)

            html = page.get("html_rendered") or page.get("html_raw") or ""
            pairs = _HREFLANG_RE.findall(html)
            if pairs:
                hreflang_pages.append(url)
                codes = [c.lower() for c, _ in pairs]
                if "x-default" not in codes:
                    hreflang_missing_xdefault.append(url)
                for code, _href in pairs:
                    # Validate rough BCP-47 shape: 'en', 'en-us', 'zh-hant'
                    if code.lower() != "x-default" and not re.fullmatch(r"[a-z]{2,3}(-[a-z0-9]{2,8})?", code.lower()):
                        invalid_hreflang.append((url, code))

        issues: list[Issue] = []
        if missing_lang:
            urls, _ = dedup_cap(missing_lang)
            issues.append(
                Issue(
                    rule_id="intl.missing_lang_attribute",
                    category=self.plugin_id,
                    title=f"Missing html lang attribute on {len(urls)} page(s)",
                    description="The <html> element has no lang attribute, which aids browsers, screen readers, and language targeting.",
                    evidence=[Evidence(description=f"No html[lang] on {u}", source_url=u) for u in urls[:15]],
                    affected_urls=urls,
                    severity=Severity.LOW,
                    business_impact="Missing language declaration can degrade accessibility (screen-reader pronunciation) and localization.",
                    seo_impact="Helps search engines and assistive tech identify content language; supports correct regional targeting.",
                    confidence_score=0.9,
                    implementation_guidance='Set the language on the root element, e.g. <html lang="en">.',
                    google_doc_url=INTL_DOC,
                    tech_stack_guidance={
                        "nextjs": "Set lang on <html> in the root layout (app/layout.tsx) or _document.",
                        "wordpress": "Ensure the theme uses language_attributes() in header.php.",
                        "manual": "Add the correct lang attribute to the <html> tag.",
                    },
                )
            )

        if hreflang_missing_xdefault:
            urls, _ = dedup_cap(hreflang_missing_xdefault)
            issues.append(
                Issue(
                    rule_id="intl.hreflang_missing_xdefault",
                    category=self.plugin_id,
                    title=f"hreflang set without x-default on {len(urls)} page(s)",
                    description="Pages declare hreflang alternates but no x-default fallback for unmatched locales.",
                    evidence=[Evidence(description=f"hreflang without x-default on {u}", source_url=u) for u in urls[:15]],
                    affected_urls=urls,
                    severity=Severity.LOW,
                    business_impact="Users whose language/region isn't listed may land on the wrong localized page.",
                    seo_impact="x-default tells Google which page to show when no better language/region match exists.",
                    confidence_score=0.8,
                    implementation_guidance='Add <link rel="alternate" hreflang="x-default" href="..."> to the hreflang set.',
                    google_doc_url=INTL_DOC,
                    tech_stack_guidance={"manual": "Include an x-default hreflang entry alongside the language/region alternates."},
                )
            )

        if invalid_hreflang:
            urls, _ = dedup_cap([u for u, _ in invalid_hreflang])
            issues.append(
                Issue(
                    rule_id="intl.invalid_hreflang_code",
                    category=self.plugin_id,
                    title=f"Invalid hreflang code(s) on {len(urls)} page(s)",
                    description="One or more hreflang values don't match the expected BCP-47 language[-region] format.",
                    evidence=[Evidence(description=f"Invalid hreflang '{code}' on {u}", raw_data={"code": code}, source_url=u) for u, code in invalid_hreflang[:15]],
                    affected_urls=urls,
                    severity=Severity.MEDIUM,
                    business_impact="Malformed hreflang codes are ignored, so localized targeting silently fails.",
                    seo_impact="Google ignores invalid hreflang annotations, negating international targeting effort.",
                    confidence_score=0.85,
                    implementation_guidance="Use valid ISO 639-1 language codes optionally with ISO 3166-1 regions, e.g. en, en-GB, x-default.",
                    google_doc_url=INTL_DOC,
                    tech_stack_guidance={"manual": "Correct hreflang values to valid BCP-47 codes (language or language-REGION)."},
                )
            )

        return issues
