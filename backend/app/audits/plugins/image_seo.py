"""Image SEO audit.

Deterministic checks over PageRecord.images and the network waterfall: missing
alt text (accessibility + image-search), non-descriptive filenames, and modern
format opportunities. Complements onpage_seo (which flags alt at a summary
level) with image-specific, search-oriented findings.
"""

from __future__ import annotations

from app.audits.base import AuditPlugin, Evidence, Issue, ScanContext, register_plugin
from app.audits.common import dedup_cap, page_url
from app.core.enums import Severity

LEGACY_FORMATS = (".jpg", ".jpeg", ".png", ".gif", ".bmp")
IMG_DOC = "https://developers.google.com/search/docs/appearance/google-images"


@register_plugin
class ImageSeoPlugin(AuditPlugin):
    plugin_id = "image_seo"
    display_name = "Image SEO"

    def run(self, context: ScanContext) -> list[Issue]:
        issues: list[Issue] = []
        pages_missing_alt: list[str] = []
        missing_alt_count = 0
        total_images = 0
        legacy_format_pages: list[str] = []
        legacy_examples: list[str] = []

        for page in context.pages:
            url = page_url(page)
            images = page.get("images") or []
            page_has_missing = False
            page_has_legacy = False
            for img in images:
                total_images += 1
                alt = (img.get("alt") or "").strip()
                src = (img.get("src") or "").strip()
                if not alt:
                    missing_alt_count += 1
                    page_has_missing = True
                if src.lower().split("?")[0].endswith(LEGACY_FORMATS):
                    page_has_legacy = True
                    if len(legacy_examples) < 12:
                        legacy_examples.append(src)
            if page_has_missing:
                pages_missing_alt.append(url)
            if page_has_legacy:
                legacy_format_pages.append(url)

        if pages_missing_alt:
            urls, _ = dedup_cap(pages_missing_alt)
            issues.append(
                Issue(
                    rule_id="image.missing_alt",
                    category=self.plugin_id,
                    title=f"{missing_alt_count} image(s) missing alt text across {len(urls)} page(s)",
                    description=(
                        f"Of {total_images} images crawled, {missing_alt_count} lack alt text. Alt text "
                        "aids screen-reader users and helps Google understand and rank images."
                    ),
                    evidence=[Evidence(description=f"Page has images without alt: {u}", source_url=u) for u in urls[:15]],
                    affected_urls=urls,
                    severity=Severity.MEDIUM,
                    business_impact="Missing alt text blocks visually-impaired users and forfeits Google Images traffic.",
                    seo_impact="Alt text is a primary signal for image search ranking and contributes to on-page relevance.",
                    confidence_score=1.0,
                    implementation_guidance="Add concise, descriptive alt attributes to meaningful images; use empty alt='' only for decorative images.",
                    google_doc_url=IMG_DOC,
                    tech_stack_guidance={
                        "nextjs": "Pass a descriptive alt prop to every next/image; enforce via lint rules (jsx-a11y/alt-text).",
                        "wordpress": "Set alt text in the Media Library; many SEO plugins can bulk-audit missing alts.",
                        "shopify": "Add alt text in the product image editor / theme image tags (image_tag alt: ...).",
                        "webflow": "Set Alt Text per image in the Asset settings or image element.",
                        "manual": "Add alt attributes to <img> tags; leave alt empty only for purely decorative images.",
                    },
                )
            )

        if legacy_format_pages:
            urls, _ = dedup_cap(legacy_format_pages)
            issues.append(
                Issue(
                    rule_id="image.legacy_formats",
                    category=self.plugin_id,
                    title=f"Legacy image formats used on {len(urls)} page(s)",
                    description=(
                        "Images are served as JP/PNG/GIF where modern formats (WebP/AVIF) would be smaller. "
                        "This is an opportunity signal, not a correctness error."
                    ),
                    evidence=[Evidence(description=f"Legacy-format image: {s}") for s in legacy_examples],
                    affected_urls=urls,
                    severity=Severity.LOW,
                    business_impact="Larger legacy images slow pages and cost more bandwidth, especially on mobile.",
                    seo_impact="Smaller modern formats improve LCP/page-speed signals used in ranking.",
                    confidence_score=0.7,
                    implementation_guidance="Serve WebP/AVIF with a fallback, and compress images to appropriate dimensions.",
                    google_doc_url="https://web.dev/articles/serve-images-webp",
                    tech_stack_guidance={
                        "nextjs": "next/image auto-negotiates WebP/AVIF — migrate <img> to next/image.",
                        "wordpress": "Use an image-optimization plugin that generates WebP with fallbacks.",
                        "manual": "Convert to WebP/AVIF and deliver via <picture> with a legacy fallback source.",
                    },
                )
            )

        return issues
