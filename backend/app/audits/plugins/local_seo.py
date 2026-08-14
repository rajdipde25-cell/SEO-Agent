"""Local SEO audit.

Heuristic signals for local-business readiness: LocalBusiness/Organization
structured data, NAP (Name/Address/Phone) presence and consistency, and a
detectable contact/location page. NAP-in-text detection is heuristic
(confidence <=0.6); structured-data presence is observable (higher).
"""

from __future__ import annotations

import re

from app.audits.base import AuditPlugin, Evidence, Issue, ScanContext, register_plugin
from app.audits.common import dedup_cap, page_url
from app.audits.schema_validation.schema_validation import _iter_types
from app.core.enums import Severity

_PHONE_RE = re.compile(r"(\+?\d[\d\s().-]{7,}\d)")
LOCAL_DOC = "https://developers.google.com/search/docs/appearance/structured-data/local-business"
LOCAL_TYPES = {"LocalBusiness", "Restaurant", "Store", "Organization"}


@register_plugin
class LocalSeoPlugin(AuditPlugin):
    plugin_id = "local_seo"
    display_name = "Local SEO"

    def run(self, context: ScanContext) -> list[Issue]:
        has_local_schema = False
        has_address_in_schema = False
        phones_seen: set[str] = set()
        contact_page = False

        for page in context.pages:
            url = page_url(page).lower()
            if any(seg in url for seg in ("/contact", "/location", "/find-us", "/store")):
                contact_page = True
            for typ, item in _iter_types(page.get("structured_data") or []):
                if typ in LOCAL_TYPES:
                    has_local_schema = True
                    if item.get("address"):
                        has_address_in_schema = True
            text = page.get("text_content") or ""
            for m in _PHONE_RE.findall(text):
                digits = re.sub(r"\D", "", m)
                if 7 <= len(digits) <= 15:
                    phones_seen.add(digits)

        issues: list[Issue] = []
        root = context.root_url

        if not has_local_schema:
            issues.append(
                Issue(
                    rule_id="local.missing_localbusiness_schema",
                    category=self.plugin_id,
                    title="No LocalBusiness/Organization structured data detected",
                    description=(
                        "No LocalBusiness/Organization schema was found across the crawl. This is a heuristic "
                        "readiness signal for local search — relevant only if this is a location-based business."
                    ),
                    evidence=[Evidence(description="No LocalBusiness/Organization JSON-LD found in crawled pages", source_url=root)],
                    affected_urls=[root],
                    severity=Severity.LOW,
                    business_impact="Local businesses without structured data miss enhanced local listings and knowledge-panel signals.",
                    seo_impact="LocalBusiness schema helps Google associate NAP details and can support local rich results.",
                    confidence_score=0.55,
                    implementation_guidance="Add LocalBusiness (or a specific subtype) JSON-LD with name, address, geo, phone, and hours.",
                    google_doc_url=LOCAL_DOC,
                    tech_stack_guidance={
                        "wordpress": "Use a local-SEO plugin or SEO plugin's Local module to emit LocalBusiness JSON-LD.",
                        "manual": "Add a LocalBusiness JSON-LD block with complete NAP + openingHours to key pages.",
                    },
                )
            )
        elif not has_address_in_schema:
            issues.append(
                Issue(
                    rule_id="local.schema_missing_address",
                    category=self.plugin_id,
                    title="Local business schema present but missing address",
                    description="LocalBusiness/Organization schema was found but has no address property.",
                    evidence=[Evidence(description="Local schema present without an 'address' property", source_url=root)],
                    affected_urls=[root],
                    severity=Severity.MEDIUM,
                    business_impact="An incomplete local listing weakens map/local visibility and user trust.",
                    seo_impact="A complete PostalAddress is important for local-result eligibility and NAP consistency.",
                    confidence_score=0.7,
                    implementation_guidance="Add a full PostalAddress (street, locality, region, postal code, country) to the local schema.",
                    google_doc_url=LOCAL_DOC,
                    tech_stack_guidance={"manual": "Populate the address (PostalAddress) fields in your LocalBusiness JSON-LD."},
                )
            )

        if len(phones_seen) > 1:
            issues.append(
                Issue(
                    rule_id="local.inconsistent_phone_nap",
                    category=self.plugin_id,
                    title=f"Multiple distinct phone numbers detected ({len(phones_seen)})",
                    description=(
                        "Several different phone numbers were found in page text. Inconsistent NAP can confuse "
                        "local search. This is a heuristic — multiple numbers may be legitimate (departments/locations)."
                    ),
                    evidence=[Evidence(description=f"Phone-like value: {p}", raw_data={"digits": p}) for p in list(phones_seen)[:8]],
                    affected_urls=[root],
                    severity=Severity.LOW,
                    business_impact="Inconsistent contact details across a site undermine trust and local ranking signals.",
                    seo_impact="Consistent NAP is a well-known local-SEO factor; discrepancies can dilute local relevance.",
                    confidence_score=0.4,
                    implementation_guidance="Standardize the primary business phone number sitewide; scope alternate numbers clearly by location/department.",
                    google_doc_url=LOCAL_DOC,
                    tech_stack_guidance={"manual": "Use one canonical NAP in the footer/contact schema; label any secondary numbers explicitly."},
                )
            )

        if not contact_page:
            issues.append(
                Issue(
                    rule_id="local.no_contact_page",
                    category=self.plugin_id,
                    title="No contact/location page detected in crawl",
                    description="No obvious contact or location page URL was found. Heuristic — the page may exist under a different path.",
                    evidence=[Evidence(description="No /contact, /location, or similar URL found in crawled set", source_url=root)],
                    affected_urls=[root],
                    severity=Severity.LOW,
                    business_impact="A clear contact/location page builds trust and helps local customers reach the business.",
                    seo_impact="Contact pages support E-E-A-T and local relevance signals.",
                    confidence_score=0.4,
                    implementation_guidance="Publish a clear Contact page with full NAP, an embedded map, and hours.",
                    google_doc_url=LOCAL_DOC,
                    tech_stack_guidance={"manual": "Add a Contact page linked from the main nav with complete, consistent NAP details."},
                )
            )

        return issues
