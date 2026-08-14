"""Structured-data / schema.org validation.

Reads PageRecord.structured_data (extruct output: JSON-LD, microdata, RDFa) and
checks presence + required-property completeness for the rich-result types
Google supports. Deterministic where it checks concrete required fields
(confidence 0.9); the "you could add schema" opportunities are lower.
"""

from __future__ import annotations

from app.audits.base import AuditPlugin, Evidence, Issue, ScanContext, register_plugin
from app.audits.common import dedup_cap, is_html_page, page_url
from app.core.enums import Severity

SD_DOC = "https://developers.google.com/search/docs/appearance/structured-data/search-gallery"

# Minimal required properties per common Google rich-result type.
REQUIRED_PROPS = {
    "Article": ["headline"],
    "NewsArticle": ["headline"],
    "BlogPosting": ["headline"],
    "Product": ["name"],
    "Recipe": ["name", "recipeIngredient"],
    "FAQPage": ["mainEntity"],
    "HowTo": ["name", "step"],
    "Event": ["name", "startDate"],
    "LocalBusiness": ["name", "address"],
    "Organization": ["name"],
    "BreadcrumbList": ["itemListElement"],
}


def _iter_types(items: list[dict]):
    """Yield (type, item_dict) from mixed extruct output (json-ld/microdata)."""
    for item in items or []:
        if not isinstance(item, dict):
            continue
        t = item.get("@type") or item.get("type")
        if isinstance(t, list):
            for tt in t:
                yield str(tt).split("/")[-1], item
        elif t:
            yield str(t).split("/")[-1], item
        # extruct microdata nests under 'properties'
        props = item.get("properties")
        if isinstance(props, dict):
            pt = item.get("type")
            if isinstance(pt, list):
                for tt in pt:
                    yield str(tt).split("/")[-1], {"@type": tt, **props}


@register_plugin
class SchemaValidationPlugin(AuditPlugin):
    plugin_id = "schema_validation"
    display_name = "Schema Validation"

    def run(self, context: ScanContext) -> list[Issue]:
        issues: list[Issue] = []
        pages_no_schema: list[str] = []
        incomplete: dict[str, list[str]] = {}   # "Type:prop" -> urls
        invalid_json_pages: list[str] = []

        for page in context.pages:
            if not is_html_page(page):
                continue
            url = page_url(page)
            sd = page.get("structured_data")
            if sd is None:
                continue
            if not sd:
                pages_no_schema.append(url)
                continue
            found_any = False
            for typ, item in _iter_types(sd):
                if typ in REQUIRED_PROPS:
                    found_any = True
                    for prop in REQUIRED_PROPS[typ]:
                        val = item.get(prop) or (item.get("properties", {}) or {}).get(prop)
                        if not val:
                            key = f"{typ}:{prop}"
                            incomplete.setdefault(key, []).append(url)
                elif typ:
                    found_any = True
            if not found_any:
                pages_no_schema.append(url)

        if pages_no_schema:
            urls, _ = dedup_cap(pages_no_schema)
            issues.append(
                Issue(
                    rule_id="schema.missing",
                    category=self.plugin_id,
                    title=f"No recognized structured data on {len(urls)} page(s)",
                    description=(
                        "These pages have no schema.org markup for a Google-supported rich-result type. "
                        "Adding relevant structured data can enable rich results."
                    ),
                    evidence=[Evidence(description=f"No supported schema on {u}", source_url=u) for u in urls[:15]],
                    affected_urls=urls,
                    severity=Severity.LOW,
                    business_impact="Missing rich results means less prominent, less clickable listings versus competitors that have them.",
                    seo_impact="Structured data can unlock rich results (stars, FAQs, breadcrumbs), improving CTR — though it is not itself a ranking boost.",
                    confidence_score=0.75,
                    implementation_guidance="Add JSON-LD for the appropriate type (Article, Product, FAQPage, etc.) and validate with the Rich Results Test.",
                    google_doc_url=SD_DOC,
                    tech_stack_guidance={
                        "nextjs": "Inject JSON-LD via a <script type='application/ld+json'> in the component or Metadata.",
                        "wordpress": "Use an SEO plugin (Yoast/RankMath) or a schema plugin to output JSON-LD.",
                        "shopify": "Many themes emit Product/Offer JSON-LD — extend theme.liquid or use a schema app.",
                        "manual": "Add hand-written JSON-LD matching your content type and validate it.",
                    },
                )
            )

        for key, pages in sorted(incomplete.items(), key=lambda kv: -len(kv[1])):
            typ, prop = key.split(":", 1)
            urls, _ = dedup_cap(pages)
            issues.append(
                Issue(
                    rule_id=f"schema.incomplete.{typ}.{prop}",
                    category=self.plugin_id,
                    title=f"{typ} schema missing required '{prop}' on {len(urls)} page(s)",
                    description=f"Existing {typ} structured data is missing the required '{prop}' property, so it won't qualify for rich results.",
                    evidence=[Evidence(description=f"{typ} without '{prop}' on {u}", raw_data={"type": typ, "missing": prop}, source_url=u) for u in urls[:12]],
                    affected_urls=urls,
                    severity=Severity.MEDIUM,
                    business_impact="Incomplete markup silently disqualifies pages from rich results despite the effort already invested.",
                    seo_impact="Google requires certain properties for rich-result eligibility; missing ones void the enhancement.",
                    confidence_score=0.9,
                    implementation_guidance=f"Add the required '{prop}' property to the {typ} structured data and re-test with the Rich Results Test.",
                    google_doc_url=SD_DOC,
                    tech_stack_guidance={"manual": f"Populate '{prop}' in the {typ} JSON-LD block on the affected pages."},
                )
            )

        return issues
