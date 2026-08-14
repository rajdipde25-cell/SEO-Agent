"""POEM = Paid / Owned / Earned media framework (the real marketing framework,
not a repurposed acronym).

Only the OWNED channel can be auto-populated from our own crawl+audit data
(the website and its content ARE the owned media, so its SEO/content health is
a factual, observable input). Paid and Earned inherently require external data
(ad platforms, backlink/PR sources) and are user-entered unless the relevant
integrations (Ahrefs/Semrush/Ads APIs) are configured — see app.integrations.

This module builds the auto-derivable OWNED entries from a completed scan. It
returns plain dicts matching the POEMEntry model's fields; persistence is the
caller's job.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.core.enums import POEMChannel, POEMSource


@dataclass
class POEMEntryDraft:
    channel: POEMChannel
    source: POEMSource
    title: str
    description: str
    metrics: dict


def build_owned_entries(
    *,
    scan_id: str,
    composite_scores: dict[str, float],
    issue_counts_by_category: dict[str, int],
    pages_crawled: int,
) -> list[POEMEntryDraft]:
    """Derive OWNED-media POEM entries from measurable owned-asset health.

    One entry per composite score computed by the scanner so the POEM
    dashboard and PDF always reflect the real scan, never placeholder text.
    """
    entries: list[POEMEntryDraft] = []

    # --- Master website health entry (always created) ----------------------
    entries.append(
        POEMEntryDraft(
            channel=POEMChannel.OWNED,
            source=POEMSource.AUTO,
            title="Website — Overall SEO & Health",
            description=(
                "Auto-derived from the latest crawl. Reflects the measurable "
                "SEO and technical health of your primary owned digital asset."
            ),
            metrics={
                "linked_scan_id": scan_id,
                "pages_crawled": pages_crawled,
                "overall_health_score": composite_scores.get("overall_health"),
                "open_issues_total": sum(issue_counts_by_category.values()),
                "open_issues_critical": sum(
                    v for k, v in issue_counts_by_category.items()
                ),
            },
        )
    )

    # --- Per-composite entries — one for every score the scanner produced --
    COMPOSITE_META: dict[str, tuple[str, str]] = {
        "technical_seo_score": (
            "Technical SEO",
            "Crawlability, redirect health, canonical tags, sitemap, robots.txt, and JS rendering.",
        ),
        "content_score": (
            "Content Quality",
            "Keyword relevance, thin content, duplicate content, and readability signals.",
        ),
        "accessibility_score": (
            "Accessibility (WCAG)",
            "WCAG 2.1 AA compliance: alt text, contrast ratios, ARIA labels, keyboard nav.",
        ),
        "eeat_score": (
            "E-E-A-T Signals",
            "Author credentials, accreditation pages, trust signals, and structured-data completeness.",
        ),
        "performance_score": (
            "Performance & Core Web Vitals",
            "LCP, CLS, FID/INP, Time to First Byte, and page-weight optimisation.",
        ),
        "security_score": (
            "Security",
            "HTTPS enforcement, mixed content, HSTS headers, and CSP policy coverage.",
        ),
        "geo_readiness_score": (
            "GEO / AI-Search Readiness",
            "Heuristic readiness to be cited by AI answer engines (ChatGPT, Gemini, Perplexity).",
        ),
        "google_compliance_score": (
            "Google Search Essentials Compliance",
            "Compliance with Google's core indexing requirements and schema validation.",
        ),
    }

    for composite_key, (label, description) in COMPOSITE_META.items():
        score = composite_scores.get(composite_key)
        if score is None:
            continue  # scanner didn't produce this score — skip, never fabricate

        # Count issues that roll up into this composite
        COMPOSITE_CATS: dict[str, list[str]] = {
            "technical_seo_score":      ["technical_seo", "crawl_budget", "js_rendering"],
            "content_score":            ["content_quality", "onpage_seo", "duplicate_content"],
            "accessibility_score":      ["accessibility"],
            "eeat_score":               ["eeat"],
            "performance_score":        ["performance", "core_web_vitals"],
            "security_score":           ["security"],
            "geo_readiness_score":      ["geo_ai_search"],
            "google_compliance_score":  ["search_essentials", "schema_validation"],
        }
        related_cats = COMPOSITE_CATS.get(composite_key, [])
        open_issues = sum(issue_counts_by_category.get(c, 0) for c in related_cats)

        entries.append(
            POEMEntryDraft(
                channel=POEMChannel.OWNED,
                source=POEMSource.AUTO,
                title=f"Owned Asset — {label}",
                description=description,
                metrics={
                    "linked_scan_id": scan_id,
                    composite_key: round(score, 1),
                    "open_issues": open_issues,
                },
            )
        )

    return entries



# Placeholder-free stubs describing what Paid/Earned WOULD auto-populate once
# integrations are configured. Returned as guidance, never as fabricated data.
def paid_earned_guidance() -> dict[str, str]:
    return {
        "paid": (
            "Connect Google Ads / Meta / LinkedIn Ads integrations to auto-populate "
            "spend, impressions, and conversions. Until then, add Paid entries manually."
        ),
        "earned": (
            "Connect Ahrefs/Semrush/DataForSEO to auto-populate backlinks, referring "
            "domains, and brand mentions. Until then, add Earned entries manually."
        ),
    }
