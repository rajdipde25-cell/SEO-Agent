"""Accessibility audit — surfaces real WCAG violations from axe-core.

The renderer runs axe-core per page and stores the raw payload in
PageRecord.axe_results. These are genuine, tool-verified rule violations, so
confidence is high (0.9). We aggregate by axe rule id across the site so the
dashboard shows "N pages fail color-contrast" rather than thousands of nodes.
"""

from __future__ import annotations

from collections import defaultdict

from app.audits.base import AuditPlugin, Evidence, Issue, ScanContext, register_plugin
from app.audits.common import dedup_cap, page_url
from app.core.enums import Severity

# Map axe impact -> our severity.
_IMPACT_SEVERITY = {
    "critical": Severity.HIGH,
    "serious": Severity.HIGH,
    "moderate": Severity.MEDIUM,
    "minor": Severity.LOW,
}


@register_plugin
class AccessibilityPlugin(AuditPlugin):
    plugin_id = "accessibility"
    display_name = "Accessibility"

    def run(self, context: ScanContext) -> list[Issue]:
        # rule_id -> {impact, help, helpUrl, pages:set, nodes:int, sample:[]}
        agg: dict[str, dict] = defaultdict(
            lambda: {"impact": "minor", "help": "", "helpUrl": None, "pages": set(), "nodes": 0, "sample": []}
        )

        for page in context.pages:
            axe = page.get("axe_results")
            if not axe:
                continue
            url = page_url(page)
            violations = axe.get("violations", []) if isinstance(axe, dict) else []
            for v in violations:
                rid = v.get("id", "unknown")
                entry = agg[rid]
                entry["impact"] = v.get("impact") or entry["impact"]
                entry["help"] = v.get("help") or entry["help"]
                entry["helpUrl"] = v.get("helpUrl") or entry["helpUrl"]
                entry["pages"].add(url)
                nodes = v.get("nodes", []) or []
                entry["nodes"] += len(nodes)
                for n in nodes[:2]:
                    target = n.get("target") or n.get("html")
                    if target and len(entry["sample"]) < 8:
                        entry["sample"].append({"url": url, "target": str(target)[:300]})

        issues: list[Issue] = []
        for rid, entry in sorted(agg.items(), key=lambda kv: -len(kv[1]["pages"])):
            urls, _ = dedup_cap(sorted(entry["pages"]))
            severity = _IMPACT_SEVERITY.get(entry["impact"], Severity.MEDIUM)
            issues.append(
                Issue(
                    rule_id=f"a11y.{rid}",
                    category=self.plugin_id,
                    title=f"Accessibility: {entry['help'] or rid} ({len(urls)} page(s))",
                    description=(
                        f"axe-core rule '{rid}' (impact: {entry['impact']}) failed on {len(urls)} page(s), "
                        f"{entry['nodes']} element(s) total. These are tool-verified WCAG violations."
                    ),
                    evidence=[
                        Evidence(description=f"{s['target']}", raw_data={"axe_rule": rid}, source_url=s["url"])
                        for s in entry["sample"]
                    ]
                    or [Evidence(description=f"axe rule {rid} failed", raw_data={"pages": len(urls)})],
                    affected_urls=urls,
                    severity=severity,
                    business_impact="Inaccessible content excludes users with disabilities and creates legal/ADA compliance risk.",
                    seo_impact="Many accessibility fixes (alt text, semantic structure, labels) also improve how search engines parse pages.",
                    confidence_score=0.9,
                    implementation_guidance=(
                        f"Follow the axe-core remediation guidance for '{rid}'. "
                        "Fix the underlying markup/ARIA/contrast issue and re-test."
                    ),
                    google_doc_url=None,  # axe/Deque helpUrl is the authoritative source, carried below
                    tech_stack_guidance={
                        "manual": (
                            f"See {entry['helpUrl']} for the specific fix. "
                            if entry["helpUrl"]
                            else "Consult the WCAG technique for this rule. "
                        )
                        + "Correct semantics, labels, roles, and color contrast, then re-run axe."
                    },
                )
            )
        return issues
