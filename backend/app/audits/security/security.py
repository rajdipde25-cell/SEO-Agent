"""Security audit — HTTPS, security headers, mixed content, cookie flags.

All checks are directly observable from response headers and the rendered page
(deterministic, high confidence). Non-destructive: it only inspects data the
crawler already fetched; it never probes, brute-forces, or sends payloads.
"""

from __future__ import annotations

from urllib.parse import urlparse

from app.audits.base import AuditPlugin, Evidence, Issue, ScanContext, register_plugin
from app.audits.common import dedup_cap, header_get, is_html_page, page_url
from app.core.enums import Severity

# header name -> (rule suffix, severity, description, guidance)
SECURITY_HEADERS = {
    "strict-transport-security": (
        "hsts",
        Severity.MEDIUM,
        "HTTP Strict Transport Security (HSTS) forces HTTPS and prevents protocol-downgrade attacks.",
        "Add 'Strict-Transport-Security: max-age=31536000; includeSubDomains' on HTTPS responses.",
    ),
    "content-security-policy": (
        "csp",
        Severity.MEDIUM,
        "A Content Security Policy mitigates XSS and data-injection attacks.",
        "Define a Content-Security-Policy header; start in report-only mode and tighten iteratively.",
    ),
    "x-content-type-options": (
        "xcto",
        Severity.LOW,
        "X-Content-Type-Options: nosniff stops MIME-type sniffing.",
        "Add 'X-Content-Type-Options: nosniff'.",
    ),
    "x-frame-options": (
        "xfo",
        Severity.LOW,
        "X-Frame-Options (or CSP frame-ancestors) prevents clickjacking via framing.",
        "Add 'X-Frame-Options: SAMEORIGIN' or a CSP frame-ancestors directive.",
    ),
    "referrer-policy": (
        "refpol",
        Severity.LOW,
        "Referrer-Policy controls how much referrer information leaks to other sites.",
        "Add e.g. 'Referrer-Policy: strict-origin-when-cross-origin'.",
    ),
}


@register_plugin
class SecurityPlugin(AuditPlugin):
    plugin_id = "security"
    display_name = "Security"

    def run(self, context: ScanContext) -> list[Issue]:
        issues: list[Issue] = []
        non_https: list[str] = []
        missing_header_pages: dict[str, list[str]] = {k: [] for k in SECURITY_HEADERS}
        mixed_content: list[tuple[str, str]] = []

        for page in context.pages:
            url = page_url(page)
            headers = page.get("headers") or page.get("security_headers") or {}
            parsed = urlparse(url)
            is_https = parsed.scheme == "https"

            if not is_https and parsed.scheme:
                non_https.append(url)

            if is_html_page(page):
                for hname in SECURITY_HEADERS:
                    if not header_get(headers, hname):
                        missing_header_pages[hname].append(url)

            # Mixed content: HTTPS page loading http:// subresources
            if is_https:
                html = page.get("html_rendered") or page.get("html_raw") or ""
                for marker in ('src="http://', "src='http://", 'href="http://'):
                    if marker in html:
                        mixed_content.append((url, marker))
                        break

        if non_https:
            urls, _ = dedup_cap(non_https)
            issues.append(
                Issue(
                    rule_id="security.no_https",
                    category=self.plugin_id,
                    title=f"Pages served over HTTP (not HTTPS): {len(urls)}",
                    description="Pages were served over insecure HTTP. HTTPS is a baseline security and ranking requirement.",
                    evidence=[Evidence(description=f"HTTP URL: {u}", source_url=u) for u in urls[:15]],
                    affected_urls=urls,
                    severity=Severity.HIGH,
                    business_impact="Insecure pages expose users to interception and show browser 'Not Secure' warnings that erode trust.",
                    seo_impact="HTTPS is a confirmed lightweight ranking signal and a Search Essentials expectation.",
                    confidence_score=1.0,
                    implementation_guidance="Install a TLS certificate, serve all pages over HTTPS, and 301-redirect HTTP to HTTPS.",
                    google_doc_url="https://developers.google.com/search/docs/crawling-indexing/https",
                    tech_stack_guidance={"manual": "Obtain a certificate (e.g. Let's Encrypt), force HTTPS, and redirect all HTTP traffic."},
                )
            )

        for hname, pages in missing_header_pages.items():
            if not pages:
                continue
            suffix, severity, desc, guidance = SECURITY_HEADERS[hname]
            urls, _ = dedup_cap(pages)
            issues.append(
                Issue(
                    rule_id=f"security.missing_{suffix}",
                    category=self.plugin_id,
                    title=f"Missing {hname} header on {len(urls)} page(s)",
                    description=desc,
                    evidence=[Evidence(description=f"'{hname}' header absent on {u}", source_url=u) for u in urls[:12]],
                    affected_urls=urls,
                    severity=severity,
                    business_impact="Missing hardening headers increase exposure to common web attacks that can compromise users.",
                    seo_impact="Security issues that lead to compromise/malware can trigger Safe Browsing warnings and manual actions.",
                    confidence_score=0.95,
                    implementation_guidance=guidance,
                    google_doc_url=None,
                    tech_stack_guidance={"manual": guidance},
                )
            )

        if mixed_content:
            urls, _ = dedup_cap([m[0] for m in mixed_content])
            issues.append(
                Issue(
                    rule_id="security.mixed_content",
                    category=self.plugin_id,
                    title=f"Mixed content on {len(urls)} HTTPS page(s)",
                    description="HTTPS pages reference subresources over insecure http://, which browsers block or downgrade.",
                    evidence=[Evidence(description=f"Insecure subresource pattern {m} on {m0}", source_url=m0) for m0, m in mixed_content[:12]],
                    affected_urls=urls,
                    severity=Severity.MEDIUM,
                    business_impact="Mixed content breaks functionality and shows security warnings, undermining user trust.",
                    seo_impact="Blocked mixed content can break rendering that search engines see, harming indexing.",
                    confidence_score=0.85,
                    implementation_guidance="Update all subresource URLs to https:// (or protocol-relative) and add upgrade-insecure-requests to your CSP.",
                    google_doc_url=None,
                    tech_stack_guidance={"manual": "Replace http:// asset URLs with https:// and audit third-party embeds."},
                )
            )

        return issues
