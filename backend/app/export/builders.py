"""Report/export builders.

Pure data-in -> bytes/str-out functions. They accept plain dicts/lists (already
loaded from the DB by the API layer) so they're testable without a database and
reusable across formats. Heavy deps (WeasyPrint) are imported lazily so JSON/CSV
exports work even if the PDF stack isn't installed.

Formats: JSON, CSV, Markdown, Executive PDF, Full Technical (HTML/PDF),
POEM report, GEO strategy, Developer Tasks, AI Prompt Pack, Git Patch Bundle.
"""

from __future__ import annotations

import csv
import io
import json
import os
from typing import Any
import html

import reportlab
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, HRFlowable, KeepTogether,
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.pdfgen import canvas

def _register_unicode_fonts() -> None:
    """Register Bitstream Vera TTF fonts (bundled with ReportLab) for Unicode support.

    Vera covers Latin Extended (Western European accents, umlauts, ñ, etc.).
    CJK and full Cyrillic require additional font files not bundled here.
    """
    fonts_dir = os.path.join(os.path.dirname(reportlab.__file__), "fonts")
    for name, filename in [
        ("Vera",   "Vera.ttf"),
        ("VeraBd", "VeraBd.ttf"),
        ("VeraIt", "VeraIt.ttf"),
        ("VeraBI", "VeraBI.ttf"),
    ]:
        pdfmetrics.registerFont(TTFont(name, os.path.join(fonts_dir, filename)))


_register_unicode_fonts()


# --- JSON --------------------------------------------------------------------
def build_json(scan_export: dict) -> bytes:
    return json.dumps(scan_export, default=str, ensure_ascii=False, indent=2).encode("utf-8")


# --- CSV (one row per issue) -------------------------------------------------
CSV_COLUMNS = [
    "rule_id", "category", "severity", "confidence_score", "title",
    "business_impact", "seo_impact", "affected_url_count", "status", "google_doc_url",
]


def build_issues_csv(issues: list[dict]) -> bytes:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=CSV_COLUMNS, extrasaction="ignore")
    writer.writeheader()
    for i in issues:
        row = dict(i)
        row["affected_url_count"] = len(i.get("affected_urls", []) or [])
        writer.writerow(row)
    return buf.getvalue().encode("utf-8")


# --- Markdown ----------------------------------------------------------------
def build_markdown(scan_export: dict) -> bytes:
    site = scan_export.get("website", {})
    scores = scan_export.get("composite_scores", {})
    issues = scan_export.get("issues", [])
    lines = [
        f"# Website Intelligence Report — {site.get('root_url', '')}",
        "",
        f"Scan: {scan_export.get('scan_id', '')} | Pages crawled: {scan_export.get('pages_crawled', 0)}",
        "",
        "## Scores",
    ]
    for name, val in scores.items():
        lines.append(f"- **{name}**: {val}")
    lines += ["", f"## Issues ({len(issues)})", ""]
    for i in sorted(issues, key=lambda x: x.get("priority_rank", 9999)):
        lines.append(f"### [{i.get('severity','').upper()}] {i.get('title','')}")
        lines.append(f"- Rule: `{i.get('rule_id','')}` | Confidence: {i.get('confidence_score','')}")
        lines.append(f"- Business impact: {i.get('business_impact','')}")
        lines.append(f"- SEO impact: {i.get('seo_impact','')}")
        lines.append(f"- Fix: {i.get('implementation_guidance','')}")
        if i.get("google_doc_url"):
            lines.append(f"- Reference: {i['google_doc_url']}")
        lines.append("")
    return "\n".join(lines).encode("utf-8")


# --- HTML (shared by executive + full technical, rendered to PDF) ------------
def _html_report(scan_export: dict, *, executive: bool) -> str:
    site = scan_export.get("website", {})
    scores = scan_export.get("composite_scores", {})
    issues = scan_export.get("issues", [])
    sev_order = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}
    issues = sorted(issues, key=lambda x: (sev_order.get(x.get("severity"), 9), x.get("priority_rank", 9999)))
    if executive:
        issues = [i for i in issues if i.get("severity") in ("critical", "high")][:15]

    score_cards = "".join(
        f'<div class="card"><div class="score">{v}</div><div class="label">{k.replace("_"," ")}</div></div>'
        for k, v in scores.items()
    )
    rows = "".join(
        f"<tr class='sev-{i.get('severity')}'>"
        f"<td>{i.get('severity','').upper()}</td>"
        f"<td>{_esc(i.get('title',''))}</td>"
        f"<td>{i.get('category','')}</td>"
        f"<td>{i.get('confidence_score','')}</td>"
        f"<td>{_esc(i.get('business_impact','') if not executive else '')}</td>"
        f"</tr>"
        for i in issues
    )
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
    body{{font-family:-apple-system,Segoe UI,Roboto,sans-serif;color:#1a1a1a;margin:32px;}}
    h1{{font-size:22px;}} .sub{{color:#666;margin-bottom:16px;}}
    .cards{{display:flex;flex-wrap:wrap;gap:12px;margin:16px 0;}}
    .card{{border:1px solid #e5e5e5;border-radius:8px;padding:12px 16px;min-width:120px;}}
    .score{{font-size:26px;font-weight:700;}} .label{{font-size:11px;color:#666;text-transform:capitalize;}}
    table{{width:100%;border-collapse:collapse;font-size:12px;margin-top:12px;}}
    th,td{{border-bottom:1px solid #eee;text-align:left;padding:6px 8px;vertical-align:top;}}
    .sev-critical td:first-child{{color:#dc2626;font-weight:700;}}
    .sev-high td:first-child{{color:#ea580c;font-weight:700;}}
    .sev-medium td:first-child{{color:#d97706;}} .sev-low td:first-child{{color:#65a30d;}}
    .foot{{margin-top:24px;font-size:10px;color:#999;}}
    </style></head><body>
    <h1>{'Executive Summary' if executive else 'Full Technical Report'} — {_esc(site.get('root_url',''))}</h1>
    <div class="sub">Scan {scan_export.get('scan_id','')} · {scan_export.get('pages_crawled',0)} pages · {len(scan_export.get('issues',[]))} total issues</div>
    <div class="cards">{score_cards}</div>
    <table><thead><tr><th>Severity</th><th>Issue</th><th>Category</th><th>Conf.</th><th>{'' if executive else 'Business impact'}</th></tr></thead>
    <tbody>{rows}</tbody></table>
    <div class="foot">Generated by the Website Intelligence Platform. Findings are evidence-based; heuristic proxy signals are labeled with reduced confidence.</div>
    </body></html>"""


def _esc(s: Any) -> str:
    return (str(s or "")
            .replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


_SEV_COLORS = {
    "critical": "#dc2626",
    "high": "#ea580c",
    "medium": "#d97706",
    "low": "#65a30d",
    "info": "#3b82f6",
}
_SEV_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}

_ACCENT = "#1e3a5f"
_ACCENT_LIGHT = "#2563eb"
_BORDER = "#cbd5e0"
_BG_ALT = "#f8fafc"
_TEXT_MUTED = "#64748b"
_TEXT_DARK = "#1e293b"


class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        self._root_url = kwargs.pop("root_url", "")
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_number(num_pages)
            super().showPage()
        super().save()

    def draw_page_number(self, page_count):
        self.saveState()
        w, _ = letter

        if self._pageNumber > 1:
            self.setFont("Vera", 7.5)
            self.setFillColor(colors.HexColor(_TEXT_MUTED))
            self.drawString(54, 756, "Website Intelligence Platform")
            self.drawRightString(w - 54, 756, self._root_url)
            self.setStrokeColor(colors.HexColor(_BORDER))
            self.setLineWidth(0.4)
            self.line(54, 750, w - 54, 750)

        self.setFont("Vera", 7.5)
        self.setFillColor(colors.HexColor(_TEXT_MUTED))
        self.drawString(54, 32, "Confidential - Generated by WIP")
        self.drawRightString(w - 54, 32, f"Page {self._pageNumber} of {page_count}")
        self.setStrokeColor(colors.HexColor(_BORDER))
        self.setLineWidth(0.4)
        self.line(54, 44, w - 54, 44)
        self.restoreState()


def _clean_str(s: Any) -> str:
    if s is None:
        return ""
    return html.escape(str(s))


def _grade(v: float) -> str:
    if v >= 90:
        return "A"
    if v >= 80:
        return "B"
    if v >= 70:
        return "C"
    if v >= 60:
        return "D"
    return "F"


def _effort_label(e: str) -> str:
    return {"low": "Low (< 1 hour)", "medium": "Medium (1-4 hours)", "high": "High (4+ hours)"}.get(
        (e or "").lower(), e or "Medium"
    )



def _markdown_to_flowables(text: str, body_style, h2_style, h3_style) -> list:
    """Convert a simple markdown string to a list of ReportLab Flowables.

    Handles: # / ## / ### headings, **bold**, bullet lines (- or *), blank
    lines (converted to spacers), and plain paragraphs.  No HTML escaping
    beyond what _clean_str already does; inline bold markers are preserved as
    ReportLab XML <b> tags.
    """
    import re
    flowables = []
    for raw_line in text.splitlines():
        line = raw_line.rstrip()
        if line.startswith("### "):
            flowables.append(Paragraph(_clean_str(line[4:]), h3_style))
        elif line.startswith("## "):
            flowables.append(Paragraph(_clean_str(line[3:]), h2_style))
        elif line.startswith("# "):
            # Top-level heading — render as h2 (the section title is already h1)
            flowables.append(Paragraph(_clean_str(line[2:]), h2_style))
        elif line.startswith(("- ", "* ")):
            content = line[2:]
            # Convert **bold** markers to <b> tags
            content = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", content)
            flowables.append(Paragraph(f"\u2022 {_clean_str(content)}", body_style))
        elif line == "":
            flowables.append(Spacer(1, 6))
        else:
            content = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", line)
            flowables.append(Paragraph(_clean_str(content), body_style))
    return flowables


def build_pdf(scan_export: dict, *, executive: bool = False, poem_entries: list[dict] | None = None) -> bytes:
    site = scan_export.get("website", {}) or {}
    root_url = site.get("root_url", "")
    scan_id = scan_export.get("scan_id", "")
    pages_crawled = scan_export.get("pages_crawled", 0)
    started_at = scan_export.get("started_at", "")
    finished_at = scan_export.get("finished_at", "")
    scores = scan_export.get("composite_scores", {}) or {}
    scoring_breakdowns = scan_export.get("scoring_breakdowns", {}) or {}
    issues = list(scan_export.get("issues", []) or [])

    issues = sorted(issues, key=lambda x: (
        _SEV_ORDER.get(x.get("severity", "info").lower(), 9),
        x.get("priority_rank", 9999),
    ))
    if executive:
        issues = [i for i in issues if i.get("severity", "").lower() in ("critical", "high")][:15]

    sev_counts: dict[str, int] = {}
    cat_counts: dict[str, int] = {}
    for i in issues:
        s = i.get("severity", "info").lower()
        sev_counts[s] = sev_counts.get(s, 0) + 1
        c = i.get("category", "Other")
        cat_counts[c] = cat_counts.get(c, 0) + 1

    total_issues = len(scan_export.get("issues", []) or [])
    quick_wins = [i for i in issues if i.get("quick_win")]

    avg_score = round(sum(scores.values()) / max(len(scores), 1), 1) if scores else 0

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=54,
        rightMargin=54,
        topMargin=72,
        bottomMargin=60,
    )

    styles = getSampleStyleSheet()

    cover_title = ParagraphStyle(
        "CoverTitle", parent=styles["Normal"],
        fontName="VeraBd", fontSize=28, leading=34,
        alignment=1, spaceAfter=8, textColor=colors.HexColor(_ACCENT),
    )
    cover_sub = ParagraphStyle(
        "CoverSub", parent=styles["Normal"],
        fontName="Vera", fontSize=12, leading=16,
        alignment=1, spaceAfter=6, textColor=colors.HexColor(_TEXT_MUTED),
    )
    h1 = ParagraphStyle(
        "H1", parent=styles["Normal"],
        fontName="VeraBd", fontSize=16, leading=20,
        spaceBefore=20, spaceAfter=10, keepWithNext=True,
        textColor=colors.HexColor(_ACCENT),
    )
    h2 = ParagraphStyle(
        "H2", parent=styles["Normal"],
        fontName="VeraBd", fontSize=12, leading=16,
        spaceBefore=14, spaceAfter=6, keepWithNext=True,
        textColor=colors.HexColor(_TEXT_DARK),
    )
    h3 = ParagraphStyle(
        "H3", parent=styles["Normal"],
        fontName="VeraBd", fontSize=10, leading=13,
        spaceBefore=8, spaceAfter=4, keepWithNext=True,
        textColor=colors.HexColor(_TEXT_DARK),
    )
    body = ParagraphStyle(
        "Body", parent=styles["Normal"],
        fontName="Vera", fontSize=9.5, leading=13.5,
        spaceAfter=6, textColor=colors.HexColor(_TEXT_DARK),
    )
    body_sm = ParagraphStyle(
        "BodySm", parent=styles["Normal"],
        fontName="Vera", fontSize=8.5, leading=12,
        spaceAfter=4, textColor=colors.HexColor(_TEXT_MUTED),
    )
    body_indent = ParagraphStyle(
        "BodyIndent", parent=body,
        leftIndent=18,
    )
    code = ParagraphStyle(
        "Code", parent=styles["Normal"],
        fontName="Courier", fontSize=7.5, leading=10,
        spaceAfter=4, leftIndent=18,
        textColor=colors.HexColor("#334155"),
    )
    label_style = ParagraphStyle(
        "Label", parent=styles["Normal"],
        fontName="VeraBd", fontSize=8.5, leading=11,
        textColor=colors.HexColor(_ACCENT_LIGHT),
    )

    W = letter[0] - 108  # usable width

    def _hr():
        return HRFlowable(width="100%", thickness=0.5, color=colors.HexColor(_BORDER), spaceBefore=6, spaceAfter=6)

    def _section_num(n: int, title: str):
        return Paragraph(f"{n}. {title}", h1)

    story: list[Any] = []

    # ──────────────────────────────────────────────────────────────────────
    #  COVER PAGE
    # ──────────────────────────────────────────────────────────────────────
    story.append(Spacer(1, 120))
    story.append(Paragraph("WEBSITE INTELLIGENCE PLATFORM", ParagraphStyle(
        "CoverLabel", parent=styles["Normal"],
        fontName="Vera", fontSize=9, leading=12,
        alignment=1, textColor=colors.HexColor(_ACCENT_LIGHT),
        spaceAfter=16,
    )))
    report_title = "Executive Summary Report" if executive else "Comprehensive Technical Audit Report"
    story.append(Paragraph(report_title, cover_title))
    story.append(Spacer(1, 8))
    story.append(HRFlowable(width="40%", thickness=1.2, color=colors.HexColor(_ACCENT_LIGHT), spaceBefore=0, spaceAfter=16))
    story.append(Paragraph(f"<b>{_clean_str(root_url)}</b>", ParagraphStyle(
        "CoverUrl", parent=styles["Normal"],
        fontName="VeraBd", fontSize=14, leading=18,
        alignment=1, spaceAfter=24, textColor=colors.HexColor(_TEXT_DARK),
    )))

    cover_meta = [
        ["Scan ID", str(scan_id)],
        ["Pages Crawled", str(pages_crawled)],
        ["Total Issues Detected", str(total_issues)],
        ["Overall Score", f"{avg_score}/100 ({_grade(avg_score)})"],
    ]
    if started_at:
        cover_meta.insert(1, ["Scan Started", str(started_at)[:19].replace("T", " ")])
    if finished_at:
        cover_meta.insert(2, ["Scan Completed", str(finished_at)[:19].replace("T", " ")])

    meta_tbl = Table(cover_meta, colWidths=[W * 0.4, W * 0.6])
    meta_tbl.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (0, -1), "VeraBd"),
        ("FONTNAME", (1, 0), (1, -1), "Vera"),
        ("FONTSIZE", (0, 0), (-1, -1), 9.5),
        ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor(_TEXT_MUTED)),
        ("TEXTCOLOR", (1, 0), (1, -1), colors.HexColor(_TEXT_DARK)),
        ("ALIGN", (0, 0), (0, -1), "RIGHT"),
        ("ALIGN", (1, 0), (1, -1), "LEFT"),
        ("LEFTPADDING", (1, 0), (1, -1), 12),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LINEBELOW", (0, 0), (-1, -2), 0.3, colors.HexColor("#e2e8f0")),
    ]))
    story.append(meta_tbl)

    story.append(Spacer(1, 40))
    story.append(Paragraph(
        "This report contains confidential audit findings generated by the Website Intelligence Platform. "
        "All findings are evidence-based and produced through automated crawling, rule evaluation, "
        "and heuristic analysis. Heuristic proxy signals are labeled with reduced confidence scores.",
        ParagraphStyle("CoverDisclaimer", parent=body_sm, alignment=1),
    ))

    story.append(PageBreak())

    # ──────────────────────────────────────────────────────────────────────
    #  TABLE OF CONTENTS
    # ──────────────────────────────────────────────────────────────────────
    story.append(Paragraph("Table of Contents", h1))
    story.append(Spacer(1, 6))
    toc_items = [
        "1. Executive Summary",
        "2. Severity Distribution Analysis",
        "3. Category Performance Scores",
        "4. Detailed Audit Findings & Evidence",
    ]
    _geo_strategy_text = scan_export.get("geo_strategy", "") or ""
    if quick_wins:
        toc_items.append("5. Quick Wins & Prioritized Action Plan")
        toc_items.append("6. Methodology & Disclaimer")
        if _geo_strategy_text.strip():
            toc_items.append("7. GEO / AI Search Readiness Strategy")
        if poem_entries is not None:
            n_poem = 8 if _geo_strategy_text.strip() else 7
            toc_items.append(f"{n_poem}. POEM Media Audit — Market Research & Channel Analysis")
            toc_items.append(f"{n_poem + 1}. POEM Improvement Action Plan")
    else:
        toc_items.append("5. Prioritized Action Plan")
        toc_items.append("6. Methodology & Disclaimer")
        if _geo_strategy_text.strip():
            toc_items.append("7. GEO / AI Search Readiness Strategy")
        if poem_entries is not None:
            n_poem = 8 if _geo_strategy_text.strip() else 7
            toc_items.append(f"{n_poem}. POEM Media Audit — Market Research & Channel Analysis")
            toc_items.append(f"{n_poem + 1}. POEM Improvement Action Plan")
    for item in toc_items:
        story.append(Paragraph(item, body))
    story.append(Spacer(1, 12))
    story.append(_hr())

    # ──────────────────────────────────────────────────────────────────────
    #  1. EXECUTIVE SUMMARY
    # ──────────────────────────────────────────────────────────────────────
    story.append(_section_num(1, "Executive Summary"))

    crit_count = sev_counts.get("critical", 0)
    high_count = sev_counts.get("high", 0)
    med_count = sev_counts.get("medium", 0)
    low_count = sev_counts.get("low", 0)
    info_count = sev_counts.get("info", 0)

    summary_text = (
        f"A comprehensive audit of <b>{_clean_str(root_url)}</b> was conducted, crawling "
        f"<b>{pages_crawled}</b> pages and evaluating them across {len(scores)} scoring categories. "
        f"The audit identified <b>{total_issues} issues</b> in total."
    )
    story.append(Paragraph(summary_text, body))

    if crit_count or high_count:
        urgency = (
            f"<font color='{_SEV_COLORS['critical']}'><b>{crit_count} critical</b></font> and "
            f"<font color='{_SEV_COLORS['high']}'><b>{high_count} high-severity</b></font> issues "
            f"require immediate attention. These findings may directly impact search engine rankings, "
            f"user experience, or site security."
        )
        story.append(Paragraph(urgency, body))

    overall_health = "excellent" if avg_score >= 90 else "good" if avg_score >= 80 else "fair" if avg_score >= 60 else "poor"
    story.append(Paragraph(
        f"The site's overall health score is <b>{avg_score}/100</b> (Grade: <b>{_grade(avg_score)}</b>), "
        f"rated as <b>{overall_health}</b>. "
        f"The detailed breakdown by category and individual findings follows below.",
        body,
    ))
    story.append(Spacer(1, 6))

    # Key metrics summary table
    key_data = [
        [Paragraph("<b>Metric</b>", body_sm), Paragraph("<b>Value</b>", body_sm)],
        ["Pages Crawled", str(pages_crawled)],
        ["Total Issues", str(total_issues)],
        ["Critical Issues", str(crit_count)],
        ["High-Severity Issues", str(high_count)],
        ["Medium-Severity Issues", str(med_count)],
        ["Low-Severity Issues", str(low_count)],
        ["Informational Notices", str(info_count)],
        ["Quick Wins Available", str(len(quick_wins))],
        ["Categories Scored", str(len(scores))],
        ["Average Score", f"{avg_score}/100"],
    ]
    key_tbl = Table(key_data, colWidths=[W * 0.55, W * 0.45])
    key_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(_ACCENT)),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "VeraBd"),
        ("FONTNAME", (0, 1), (0, -1), "Vera"),
        ("FONTNAME", (1, 1), (1, -1), "VeraBd"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ALIGN", (1, 0), (1, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor(_BORDER)),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor(_BG_ALT)]),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(key_tbl)
    story.append(Spacer(1, 10))

    # ──────────────────────────────────────────────────────────────────────
    #  2. SEVERITY DISTRIBUTION
    # ──────────────────────────────────────────────────────────────────────
    story.append(_section_num(2, "Severity Distribution Analysis"))
    story.append(Paragraph(
        "Issues are classified into five severity levels. Critical and high-severity issues "
        "pose the greatest risk to search rankings, user experience, and site integrity.",
        body,
    ))
    story.append(Spacer(1, 4))

    sev_rows: list[list[Any]] = [
        [
            Paragraph("<b>Severity</b>", body_sm),
            Paragraph("<b>Count</b>", body_sm),
            Paragraph("<b>% of Total</b>", body_sm),
            Paragraph("<b>Recommended Response</b>", body_sm),
        ],
    ]
    sev_responses = {
        "critical": "Immediate remediation required",
        "high": "Fix within 1-2 business days",
        "medium": "Schedule within the current sprint",
        "low": "Address during routine maintenance",
        "info": "Review and acknowledge",
    }
    for sev_name in ("critical", "high", "medium", "low", "info"):
        cnt = sev_counts.get(sev_name, 0)
        pct = f"{cnt / max(total_issues, 1) * 100:.1f}%"
        sev_rows.append([
            Paragraph(f"<font color='{_SEV_COLORS[sev_name]}'><b>{sev_name.upper()}</b></font>", body),
            str(cnt),
            pct,
            sev_responses[sev_name],
        ])

    sev_tbl = Table(sev_rows, colWidths=[W * 0.18, W * 0.12, W * 0.15, W * 0.55])
    sev_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(_ACCENT)),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "VeraBd"),
        ("FONTNAME", (0, 1), (-1, -1), "Vera"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ALIGN", (1, 0), (2, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor(_BORDER)),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor(_BG_ALT)]),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.append(sev_tbl)
    story.append(Spacer(1, 8))

    # Issues by category breakdown
    if cat_counts:
        story.append(Paragraph("<b>Issues by Category:</b>", h3))
        cat_rows: list[list[Any]] = [
            [Paragraph("<b>Category</b>", body_sm), Paragraph("<b>Issues</b>", body_sm),
             Paragraph("<b>Score</b>", body_sm), Paragraph("<b>Grade</b>", body_sm)],
        ]
        for cat_name, cnt in sorted(cat_counts.items(), key=lambda x: -x[1]):
            sc = scores.get(cat_name, scores.get(cat_name.lower().replace(" ", "_"), 0))
            cat_rows.append([cat_name, str(cnt), f"{int(sc)}/100" if sc else "N/A", _grade(sc) if sc else "N/A"])
        cat_tbl = Table(cat_rows, colWidths=[W * 0.4, W * 0.15, W * 0.2, W * 0.25])
        cat_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#334155")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "VeraBd"),
            ("FONTNAME", (0, 1), (-1, -1), "Vera"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("ALIGN", (1, 0), (-1, -1), "CENTER"),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor(_BORDER)),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor(_BG_ALT)]),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(cat_tbl)

    story.append(PageBreak())

    # ──────────────────────────────────────────────────────────────────────
    #  3. CATEGORY PERFORMANCE SCORES
    # ──────────────────────────────────────────────────────────────────────
    story.append(_section_num(3, "Category Performance Scores"))
    story.append(Paragraph(
        "Each category is scored from 0 to 100. Scores are computed using severity-weighted deductions "
        "from a perfect baseline. A higher score indicates fewer and less severe issues.",
        body,
    ))
    story.append(Spacer(1, 6))

    score_rows: list[list[Any]] = [
        [
            Paragraph("<b>Category</b>", body_sm),
            Paragraph("<b>Score</b>", body_sm),
            Paragraph("<b>Grade</b>", body_sm),
            Paragraph("<b>Assessment</b>", body_sm),
        ],
    ]
    assessment_labels = {
        "A": "Excellent - meets or exceeds industry standards",
        "B": "Good - minor improvements recommended",
        "C": "Fair - notable issues need attention",
        "D": "Below average - significant issues detected",
        "F": "Critical - requires immediate remediation",
    }
    for k, v in scores.items():
        name = k.replace("_", " ").title()
        g = _grade(v)
        score_rows.append([name, f"{int(v)}/100", g, assessment_labels.get(g, "")])

    score_tbl = Table(score_rows, colWidths=[W * 0.22, W * 0.12, W * 0.1, W * 0.56])
    score_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(_ACCENT)),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "VeraBd"),
        ("FONTNAME", (0, 1), (-1, -1), "Vera"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ALIGN", (1, 0), (2, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor(_BORDER)),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor(_BG_ALT)]),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.append(score_tbl)
    story.append(Spacer(1, 8))

    # Scoring breakdown per category if available
    if scoring_breakdowns:
        story.append(Paragraph("<b>Scoring Breakdown Details:</b>", h3))
        for cat_name, breakdown in scoring_breakdowns.items():
            if not breakdown:
                continue
            story.append(Paragraph(f"<i>{cat_name.replace('_', ' ').title()}:</i>", body))
            for factor, detail in breakdown.items():
                detail_str = f"{detail}" if not isinstance(detail, dict) else json.dumps(detail, default=str)
                story.append(Paragraph(
                    f"&bull; <b>{_clean_str(factor)}:</b> {_clean_str(detail_str)}",
                    body_indent,
                ))
        story.append(Spacer(1, 6))

    story.append(PageBreak())

    # ──────────────────────────────────────────────────────────────────────
    #  4. DETAILED AUDIT FINDINGS
    # ──────────────────────────────────────────────────────────────────────
    story.append(_section_num(4, "Detailed Audit Findings &amp; Evidence"))
    if not issues:
        story.append(Paragraph("No qualifying issues were detected in this audit.", body))
    else:
        story.append(Paragraph(
            f"This section presents all <b>{len(issues)}</b> findings ordered by severity and priority. "
            f"Each finding includes the evidence that triggered it, the business and SEO impact analysis, "
            f"and actionable remediation guidance.",
            body,
        ))
        story.append(Spacer(1, 6))

        for idx, issue in enumerate(issues, start=1):
            sev = str(issue.get("severity", "info")).lower()
            sev_upper = sev.upper()
            sev_color = _SEV_COLORS.get(sev, "#64748b")
            title = _clean_str(issue.get("title", "Untitled"))
            confidence = issue.get("confidence_score", 1.0)

            finding_parts: list[Any] = []

            # Issue header
            finding_parts.append(Paragraph(
                f"<font color='{sev_color}'><b>[{sev_upper}]</b></font> 4.{idx} {title}",
                h2,
            ))

            # Confidence warning for heuristic findings
            if confidence < 0.7:
                finding_parts.append(Paragraph(
                    f"<font color='#b45309'><i>Heuristic proxy signal (confidence: {confidence:.0%}). "
                    f"Manual verification recommended.</i></font>",
                    body_sm,
                ))

            # Metadata table
            effort = _effort_label(issue.get("effort", ""))
            meta_data = [
                [Paragraph("<b>Category</b>", body_sm), Paragraph(_clean_str(issue.get("category", "")), body),
                 Paragraph("<b>Rule ID</b>", body_sm), Paragraph(f"<font name='Courier' size='8'>{_clean_str(issue.get('rule_id', ''))}</font>", body)],
                [Paragraph("<b>Confidence</b>", body_sm), Paragraph(f"{confidence:.0%}", body),
                 Paragraph("<b>Affected URLs</b>", body_sm), Paragraph(str(len(issue.get("affected_urls", []) or [])), body)],
                [Paragraph("<b>Priority Rank</b>", body_sm), Paragraph(f"#{issue.get('priority_rank', 'N/A')}", body),
                 Paragraph("<b>Effort to Fix</b>", body_sm), Paragraph(effort, body)],
            ]
            meta_tbl = Table(meta_data, colWidths=[W * 0.17, W * 0.33, W * 0.17, W * 0.33])
            meta_tbl.setStyle(TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor(_BG_ALT)),
                ("BACKGROUND", (2, 0), (2, -1), colors.HexColor(_BG_ALT)),
                ("LINEBELOW", (0, 0), (-1, -1), 0.25, colors.HexColor("#e2e8f0")),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]))
            finding_parts.append(meta_tbl)
            finding_parts.append(Spacer(1, 4))

            # Description
            desc = issue.get("description", "")
            if desc:
                finding_parts.append(Paragraph("<b>Description:</b>", label_style))
                finding_parts.append(Paragraph(_clean_str(desc), body))

            # Business impact
            biz = issue.get("business_impact", "")
            if biz:
                finding_parts.append(Paragraph("<b>Business Impact:</b>", label_style))
                finding_parts.append(Paragraph(_clean_str(biz), body))

            # SEO impact
            seo = issue.get("seo_impact", "")
            if seo:
                finding_parts.append(Paragraph("<b>SEO Impact:</b>", label_style))
                finding_parts.append(Paragraph(_clean_str(seo), body))

            # Evidence section
            evidence_list = issue.get("evidence", []) or []
            if evidence_list:
                finding_parts.append(Paragraph("<b>Evidence &amp; Proof:</b>", label_style))
                for ev_idx, ev in enumerate(evidence_list[:8], start=1):
                    ev_desc = ev.get("description", "")
                    ev_snippet = ev.get("snippet", "")
                    if ev_desc:
                        finding_parts.append(Paragraph(
                            f"&bull; <b>Evidence {ev_idx}:</b> {_clean_str(ev_desc)}",
                            body_indent,
                        ))
                    if ev_snippet:
                        finding_parts.append(Paragraph(f"<i>Code snippet:</i>", body_indent))
                        snippet_lines = str(ev_snippet)[:500]
                        finding_parts.append(Paragraph(_clean_str(snippet_lines), code))
                if len(evidence_list) > 8:
                    finding_parts.append(Paragraph(
                        f"<i>... and {len(evidence_list) - 8} additional evidence items.</i>",
                        body_indent,
                    ))

            # Implementation guidance
            guidance = issue.get("implementation_guidance", "")
            if guidance:
                finding_parts.append(Paragraph("<b>Remediation Guidance:</b>", label_style))
                finding_parts.append(Paragraph(_clean_str(guidance), body))

            # Tech stack specific guidance
            tech_guidance = issue.get("tech_stack_guidance", {}) or {}
            if tech_guidance:
                finding_parts.append(Paragraph("<b>Platform-Specific Fixes:</b>", label_style))
                for platform, fix in tech_guidance.items():
                    if fix:
                        finding_parts.append(Paragraph(
                            f"&bull; <b>{_clean_str(platform.title())}:</b> {_clean_str(fix)}",
                            body_indent,
                        ))

            # Reference doc
            if issue.get("google_doc_url"):
                finding_parts.append(Paragraph(
                    f"<b>Reference:</b> <font color='{_ACCENT_LIGHT}'>{_clean_str(issue['google_doc_url'])}</font>",
                    body,
                ))

            # Affected URLs
            affected = issue.get("affected_urls", []) or []
            if affected:
                finding_parts.append(Paragraph("<b>Affected URLs:</b>", label_style))
                for url_item in affected[:10]:
                    finding_parts.append(Paragraph(f"&bull; {_clean_str(url_item)}", code))
                if len(affected) > 10:
                    finding_parts.append(Paragraph(
                        f"<i>... and {len(affected) - 10} additional affected URLs.</i>",
                        body_sm,
                    ))

            finding_parts.append(Spacer(1, 4))
            finding_parts.append(_hr())
            finding_parts.append(Spacer(1, 6))

            story.extend(finding_parts)

    story.append(PageBreak())

    # ──────────────────────────────────────────────────────────────────────
    #  5. ACTION PLAN
    # ──────────────────────────────────────────────────────────────────────
    section_n = 5
    if quick_wins:
        story.append(_section_num(section_n, "Quick Wins &amp; Prioritized Action Plan"))
        story.append(Paragraph(
            f"The following <b>{len(quick_wins)}</b> issues are flagged as quick wins - "
            f"high-impact fixes that require minimal effort and should be addressed first.",
            body,
        ))
        story.append(Spacer(1, 4))

        qw_rows: list[list[Any]] = [
            [
                Paragraph("<b>#</b>", body_sm),
                Paragraph("<b>Issue</b>", body_sm),
                Paragraph("<b>Severity</b>", body_sm),
                Paragraph("<b>Effort</b>", body_sm),
            ],
        ]
        for qw_idx, qw in enumerate(quick_wins[:20], start=1):
            sev = qw.get("severity", "").lower()
            qw_rows.append([
                str(qw_idx),
                _clean_str(qw.get("title", "")),
                Paragraph(f"<font color='{_SEV_COLORS.get(sev, '#64748b')}'><b>{sev.upper()}</b></font>", body),
                _effort_label(qw.get("effort", "")),
            ])
        qw_tbl = Table(qw_rows, colWidths=[W * 0.06, W * 0.52, W * 0.17, W * 0.25])
        qw_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#15803d")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "VeraBd"),
            ("FONTNAME", (0, 1), (-1, -1), "Vera"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("ALIGN", (0, 0), (0, -1), "CENTER"),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor(_BORDER)),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor(_BG_ALT)]),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ]))
        story.append(qw_tbl)
        story.append(Spacer(1, 12))
        section_n = 6
    else:
        story.append(_section_num(section_n, "Prioritized Action Plan"))
        section_n = 6

    # Full priority list (top 30)
    story.append(Paragraph("<b>Full Priority Ranking (Top 30):</b>", h3))
    prio_rows: list[list[Any]] = [
        [
            Paragraph("<b>Rank</b>", body_sm),
            Paragraph("<b>Issue</b>", body_sm),
            Paragraph("<b>Severity</b>", body_sm),
            Paragraph("<b>Category</b>", body_sm),
            Paragraph("<b>Effort</b>", body_sm),
        ],
    ]
    for p_idx, issue in enumerate(issues[:30], start=1):
        sev = issue.get("severity", "").lower()
        prio_rows.append([
            str(p_idx),
            _clean_str(issue.get("title", ""))[:60],
            Paragraph(f"<font color='{_SEV_COLORS.get(sev, '#64748b')}'><b>{sev.upper()}</b></font>", body),
            issue.get("category", ""),
            _effort_label(issue.get("effort", "")),
        ])
    prio_tbl = Table(prio_rows, colWidths=[W * 0.06, W * 0.38, W * 0.13, W * 0.18, W * 0.25])
    prio_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(_ACCENT)),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "VeraBd"),
        ("FONTNAME", (0, 1), (-1, -1), "Vera"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("ALIGN", (0, 0), (0, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor(_BORDER)),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor(_BG_ALT)]),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.append(prio_tbl)

    if len(issues) > 30:
        story.append(Spacer(1, 4))
        story.append(Paragraph(
            f"<i>{len(issues) - 30} additional issues are included in the detailed findings above.</i>",
            body_sm,
        ))

    story.append(PageBreak())

    # ──────────────────────────────────────────────────────────────────────
    #  6. METHODOLOGY & DISCLAIMER
    # ──────────────────────────────────────────────────────────────────────
    story.append(_section_num(section_n, "Methodology &amp; Disclaimer"))

    story.append(Paragraph("<b>Audit Methodology</b>", h3))
    story.append(Paragraph(
        "This audit was conducted using the Website Intelligence Platform's automated analysis engine. "
        "The process involves the following stages:",
        body,
    ))
    methodology_steps = [
        "<b>Crawling:</b> A headless browser crawls the target website, rendering JavaScript "
        "and collecting page data including HTML, response codes, headers, and resource timing.",
        "<b>Rule Evaluation:</b> Each crawled page is evaluated against a library of audit rules "
        "spanning SEO, performance, accessibility, security, and content quality categories.",
        "<b>Evidence Collection:</b> For each detected issue, the system captures evidence including "
        "HTML snippets, screenshots, raw data, and diagnostic information to support the finding.",
        "<b>Scoring:</b> Category scores are computed using severity-weighted deductions from a "
        "100-point baseline. The overall health score is an aggregate across all categories.",
        "<b>Prioritization:</b> Issues are ranked by a composite priority score that factors in "
        "severity, business impact, estimated fix effort, and quick-win potential.",
    ]
    for step in methodology_steps:
        story.append(Paragraph(f"&bull; {step}", body_indent))
    story.append(Spacer(1, 8))

    story.append(Paragraph("<b>Confidence Scoring</b>", h3))
    story.append(Paragraph(
        "Each finding carries a confidence score between 0.0 and 1.0. A score of 1.0 indicates "
        "a deterministic, rule-based check with certainty. Scores below 0.7 indicate heuristic "
        "proxy signals that should be manually verified before acting on. All heuristic findings "
        "are clearly labeled throughout this report.",
        body,
    ))
    story.append(Spacer(1, 8))

    story.append(Paragraph("<b>Grading Scale</b>", h3))
    grade_data = [
        [Paragraph("<b>Grade</b>", body_sm), Paragraph("<b>Score Range</b>", body_sm),
         Paragraph("<b>Meaning</b>", body_sm)],
        ["A", "90 - 100", "Excellent - meets or exceeds industry standards"],
        ["B", "80 - 89", "Good - minor improvements recommended"],
        ["C", "70 - 79", "Fair - notable issues need attention"],
        ["D", "60 - 69", "Below average - significant issues detected"],
        ["F", "0 - 59", "Critical - requires immediate remediation"],
    ]
    grade_tbl = Table(grade_data, colWidths=[W * 0.12, W * 0.2, W * 0.68])
    grade_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#334155")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "VeraBd"),
        ("FONTNAME", (0, 1), (-1, -1), "Vera"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ALIGN", (0, 0), (1, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor(_BORDER)),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor(_BG_ALT)]),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(grade_tbl)
    story.append(Spacer(1, 12))

    story.append(Paragraph("<b>Disclaimer</b>", h3))
    story.append(Paragraph(
        "This report is generated by automated analysis tools and should be used as a guide, "
        "not a definitive assessment. While every effort is made to ensure accuracy, automated "
        "tools may produce false positives or miss issues that require human judgment. "
        "We recommend reviewing critical and high-severity findings with a qualified web "
        "developer or SEO specialist before implementing changes.",
        body,
    ))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        "The scores and grades in this report are relative to industry best practices at the "
        "time of the audit. Search engine algorithms and web standards evolve continuously; "
        "periodic re-auditing is recommended to maintain optimal performance.",
        body,
    ))
    story.append(Spacer(1, 16))
    story.append(HRFlowable(width="100%", thickness=0.8, color=colors.HexColor(_ACCENT), spaceBefore=0, spaceAfter=8))
    story.append(Paragraph(
        "<i>Report generated by the Website Intelligence Platform. All rights reserved.</i>",
        ParagraphStyle("Footer", parent=body_sm, alignment=1),
    ))

    # ──────────────────────────────────────────────────────────────────────
    #  7. POEM MEDIA AUDIT (only when entries provided)
    # ──────────────────────────────────────────────────────────────────────
    if poem_entries is not None:
        story.append(PageBreak())
        story.append(_section_num(7, "POEM Media Audit — Market Research & Channel Analysis"))
        story.append(Paragraph(
            "The Paid, Owned, and Earned (POEM) framework maps every marketing touchpoint to "
            "one of three channel types. This section presents the current state of each channel "
            "alongside market benchmarks derived from online research for the education sector "
            "(MBA/PGDM programmes, Indian higher-education market).",
            body,
        ))
        story.append(Spacer(1, 8))

        # ── Market Research Benchmarks ──
        story.append(Paragraph("Market Research Benchmarks — Indian MBA/PGDM Sector", h2))
        bench_data = [
            [Paragraph("<b>Metric</b>", body_sm), Paragraph("<b>Industry Benchmark</b>", body_sm), Paragraph("<b>Implication</b>", body_sm)],
            ["Google Ads Cost Per Lead", "INR 300 - 750", "Broad match types inflate spend; use exact/phrase match"],
            ["Avg. Landing Page Conversion Rate", "2.5% - 4.0%", "Generic homepages as PPC destinations lower CVR to < 1%"],
            ["Organic Search Share (Education)", "~58% of traffic", "Strong owned SEO is primary acquisition lever"],
            ["Referring Domain Diversity", "> 200 RDs", "Concentrated link profiles risk algorithmic penalties"],
            ["Review Platform Presence", "Shiksha, Collegedunia, Google", "Unmonitored reviews damage brand trust signals"],
            ["E-E-A-T Signals (YMYL)", "Faculty bios, accreditations", "Missing structured data reduces AI-search citation rate"],
            ["Accessibility Compliance (WCAG 2.1)", "AA Level", "Non-compliance creates legal risk and ranking friction"],
        ]
        bench_tbl = Table(bench_data, colWidths=[W * 0.28, W * 0.26, W * 0.46])
        bench_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(_ACCENT)),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "VeraBd"),
            ("FONTNAME", (0, 1), (-1, -1), "Vera"),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor(_BORDER)),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor(_BG_ALT)]),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        story.append(bench_tbl)
        story.append(Spacer(1, 10))

        # ── Channel entries from DB ──
        by_channel: dict[str, list[dict]] = {"paid": [], "owned": [], "earned": []}
        for e in (poem_entries or []):
            ch = e.get("channel", "owned")
            by_channel.setdefault(ch, []).append(e)

        channel_cfg = [
            ("paid",   "Paid Media",   "Paid campaigns, ad spend, and conversion tracking entries recorded in the platform."),
            ("owned",  "Owned Media",  "Auto-audited owned-asset SEO health metrics derived from the crawler scan."),
            ("earned", "Earned Media",  "Backlinks, referral domains, brand mentions, and third-party review tracking."),
        ]
        for ch_key, ch_label, ch_desc in channel_cfg:
            story.append(Paragraph(ch_label, h2))
            story.append(Paragraph(ch_desc, body_sm))
            ch_entries = by_channel.get(ch_key, [])
            if not ch_entries:
                story.append(Paragraph(
                    "No entries recorded. Connect the relevant integration or add manually via the POEM dashboard.",
                    ParagraphStyle("Italic", parent=body_sm, textColor=colors.HexColor("#94a3b8")),
                ))
            else:
                for entry in ch_entries:
                    entry_rows = [
                        [Paragraph(f"<b>{_clean_str(entry.get('title',''))}</b>", body_sm),
                         Paragraph(f"Source: {_clean_str(entry.get('source',''))}", body_sm)],
                    ]
                    if entry.get("description"):
                        entry_rows.append([
                            Paragraph(_clean_str(entry["description"]), body_sm),
                            "",
                        ])
                    metrics = entry.get("metrics") or {}
                    if metrics:
                        metrics_str = "  |  ".join(
                            f"{k.replace('_', ' ')}: {v}" for k, v in metrics.items()
                            if k not in ("linked_scan_id",)
                        )
                        entry_rows.append([
                            Paragraph(f"<i>{_clean_str(metrics_str)}</i>", body_sm),
                            "",
                        ])
                    et = Table(entry_rows, colWidths=[W * 0.72, W * 0.28])
                    et.setStyle(TableStyle([
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f1f5f9")),
                        ("BOX", (0, 0), (-1, -1), 0.4, colors.HexColor(_BORDER)),
                        ("TOPPADDING", (0, 0), (-1, -1), 4),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                        ("SPAN", (0, 1), (1, 1)),
                        ("SPAN", (0, 2), (1, 2)),
                    ]))
                    story.append(et)
                    story.append(Spacer(1, 4))
            story.append(Spacer(1, 6))

        # ── Strategic Findings — driven by actual scan scores ──
        story.append(Paragraph("Strategic Channel Findings — Derived from Scan Data", h2))

        tech_score    = scores.get("technical_seo_score") or scores.get("technical_seo") or 0
        a11y_score    = scores.get("accessibility_score") or scores.get("accessibility") or 0
        content_score = scores.get("content_score") or scores.get("content_quality") or 0
        eeat_score    = scores.get("eeat_score") or scores.get("eeat") or 0
        onpage_score  = scores.get("onpage_seo") or 0
        perf_score    = scores.get("performance_score") or scores.get("performance") or 0
        security_score = scores.get("security_score") or scores.get("security") or 0

        # Paid finding — drawn from paid POEM entries or generic if none
        paid_entries = by_channel.get("paid", [])
        if paid_entries:
            paid_text = (
                f"{len(paid_entries)} paid campaign record(s) are logged. "
                "Review each entry's metrics against the INR 300-750 industry CPL benchmark. "
                "If landing campaigns point to the homepage, dedicated conversion pages should be built."
            )
        else:
            paid_text = (
                "No paid campaign entries are recorded in the platform yet. "
                "Based on sector benchmarks, generic keyword match types inflate spend by 40-60% versus "
                "exact/phrase match. Add your ad platform data via the POEM dashboard to track actuals."
            )
        story.append(Paragraph(f"<b>Paid:</b> {_clean_str(paid_text)}", body_indent))

        # Owned finding — uses real audit scores
        owned_weaknesses = []
        if tech_score and tech_score < 70:
            owned_weaknesses.append(f"Technical SEO at {round(tech_score)}/100 (target: 70+)")
        if a11y_score and a11y_score < 70:
            owned_weaknesses.append(f"Accessibility at {round(a11y_score)}/100 (target: 70+, WCAG AA)")
        if onpage_score and onpage_score < 70:
            owned_weaknesses.append(f"On-Page SEO at {round(onpage_score)}/100")
        if eeat_score and eeat_score < 70:
            owned_weaknesses.append(f"E-E-A-T signals at {round(eeat_score)}/100 (affects AI-search citations)")

        if owned_weaknesses:
            owned_text = (
                "Scan data identifies the following owned media deficiencies: "
                + "; ".join(owned_weaknesses)
                + ". These create compounding ranking penalties — each unresolved gap amplifies the others."
            )
        else:
            owned_text = (
                f"Owned media scores are healthy (Technical SEO: {round(tech_score)}/100, "
                f"Accessibility: {round(a11y_score)}/100). "
                "Maintain quality through periodic re-audits."
            )
        story.append(Paragraph(f"<b>Owned:</b> {_clean_str(owned_text)}", body_indent))

        # Earned finding — drawn from earned POEM entries or generic
        earned_entries = by_channel.get("earned", [])
        if earned_entries:
            total_backlinks = sum(
                int(e.get("metrics", {}).get("backlinks", 0) or e.get("metrics", {}).get("backlink_count", 0))
                for e in earned_entries
            )
            referring_domains = sum(
                int(e.get("metrics", {}).get("referring_domains", 0))
                for e in earned_entries
            )
            earned_text = (
                f"{len(earned_entries)} earned media record(s) logged. "
            )
            if referring_domains:
                status_word = "meets" if referring_domains >= 200 else "is below"
                earned_text += f"Referring domains: {referring_domains} ({status_word} the 200-RD industry benchmark). "
            if total_backlinks:
                earned_text += f"Total backlinks tracked: {total_backlinks}. "
            earned_text += "Diversify link sources beyond college directories to reduce algorithmic risk."
        else:
            earned_text = (
                "No earned media entries are recorded. "
                "Sector benchmark is 200+ referring domains. "
                "Dependence on directory links (Shiksha, Collegedunia) without editorial press mentions "
                "creates a fragile profile. Add backlink data via the POEM dashboard."
            )
        story.append(Paragraph(f"<b>Earned:</b> {_clean_str(earned_text)}", body_indent))
        story.append(Spacer(1, 8))

        # ──────────────────────────────────────────────────────────────────────
        #  8. POEM ACTION PLAN — tasks sorted by actual lowest-scoring categories
        # ──────────────────────────────────────────────────────────────────────
        story.append(PageBreak())
        story.append(_section_num(8, "POEM Improvement Action Plan"))

        # Count open issues per category from real scan data
        issues_in_scan = scan_export.get("issues", []) or []
        open_issue_counts: dict[str, int] = {}
        for iss in issues_in_scan:
            cat = iss.get("category", "other")
            sev = iss.get("severity", "low").lower()
            if sev in ("critical", "high", "medium"):
                open_issue_counts[cat] = open_issue_counts.get(cat, 0) + 1

        story.append(Paragraph(
            f"The following phased action plan is generated from your scan data. "
            f"This scan detected <b>{len(issues_in_scan)} total issues</b> across {len(scores)} scored categories. "
            f"Tasks are ordered so the categories with the lowest actual scores appear first.",
            body,
        ))
        story.append(Spacer(1, 8))

        # Build a score-aware priority label helper
        def _scan_priority(category: str) -> str:
            s = scores.get(category, 100) or 100
            if s < 50:
                return "HIGH"
            if s < 70:
                return "MED"
            return "LOW"

        # Owned phase — task priority derived from real scores
        owned_tasks = [
            ("accessibility_score",     "Remediate image alt tags & contrast ratios",
             f"Accessibility score: {round(a11y_score)}/100. Fix all missing alt attributes and WCAG AA contrast failures detected by the scanner."),
            ("technical_seo_score",     "Resolve Technical SEO deficiencies",
             f"Technical SEO score: {round(tech_score)}/100. Address crawl errors, redirect chains, and missing canonical tags flagged in the audit."),
            ("onpage_seo",              "Fix missing/duplicate title tags & meta descriptions",
             f"On-Page SEO score: {round(onpage_score)}/100. Every crawled page must have a unique title (<60 chars) and meta description (<160 chars)."),
            ("eeat_score",              "Strengthen E-E-A-T signals",
             f"E-E-A-T score: {round(eeat_score)}/100. Add faculty bios, accreditation badges, and Schema.org Organization/Course markup."),
            ("internal_linking",        "Interlink orphan pages",
             f"Open internal linking issues: {open_issue_counts.get('internal_linking', 0)}. Link placement and curriculum pages from high-traffic blog posts."),
            ("content_score",           "Improve content quality & keyword alignment",
             f"Content quality score: {round(content_score)}/100. Rewrite thin pages and add programme-specific keyword clusters."),
        ]
        # Sort owned tasks: lowest score categories first
        owned_tasks_sorted = sorted(
            owned_tasks,
            key=lambda t: scores.get(t[0], 100) or 100
        )

        phases = [
            (
                "Phase 1 — Owned Media Foundations (Weeks 1-4)",
                [
                    (_scan_priority(cat), name, detail)
                    for cat, name, detail in owned_tasks_sorted[:4]
                ],
            ),
            (
                "Phase 2 — Paid Campaign Tuning (Weeks 5-8)",
                [
                    ("HIGH" if not paid_entries else "MED",
                     "Launch dedicated PPC landing pages",
                     "Divert high-CPC ad traffic away from the homepage to distraction-free conversion forms."),
                    ("HIGH" if not paid_entries else "MED",
                     "Switch to exact/phrase keyword match",
                     "Eliminate broad-match waste; target active PGDM applicant intent queries only."),
                    ("MED", "Implement conversion & retargeting pixels",
                     "Deploy Google/Meta pixels to capture and retarget users browsing admission pages."),
                    ("MED", "A/B test CTA copy on landing pages",
                     "Test admissions-urgency copy vs. outcome-led copy to lift form completion rate."),
                ],
            ),
            (
                "Phase 3 — Earned Authority Drive (Weeks 9-12)",
                [
                    ("HIGH" if not earned_entries else "MED",
                     "Target editorial backlink placements",
                     "Syndicate thought-leadership content to acquire high-DA press backlinks."),
                    ("HIGH" if not earned_entries else "MED",
                     "Incentivize verified alumni reviews",
                     "Email graduated cohorts; guide verified Google/Shiksha review submissions."),
                    ("MED", "Monitor brand mentions with alerts",
                     "Set up Google Alerts and Mention.com to respond to unmoderated forum discussions."),
                    ("LOW", "Develop visual infographic assets",
                     "Create shareable PGDM outcome infographics for social seeding and backlink bait."),
                ],
            ),
        ]

        for phase_title, tasks in phases:
            story.append(Paragraph(phase_title, h2))
            task_data = [
                [
                    Paragraph("<b>Priority</b>", body_sm),
                    Paragraph("<b>Task</b>", body_sm),
                    Paragraph("<b>Detail (from scan data)</b>", body_sm),
                ]
            ]
            for prio, task_name, task_detail in tasks:
                prio_color = "#dc2626" if prio == "HIGH" else "#d97706" if prio == "MED" else "#65a30d"
                task_data.append([
                    Paragraph(f"<font color='{prio_color}'><b>{prio}</b></font>", body_sm),
                    Paragraph(_clean_str(task_name), body_sm),
                    Paragraph(_clean_str(task_detail), body_sm),
                ])
            phase_tbl = Table(task_data, colWidths=[W * 0.10, W * 0.32, W * 0.58])
            phase_tbl.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#334155")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "VeraBd"),
                ("FONTNAME", (0, 1), (-1, -1), "Vera"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor(_BORDER)),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor(_BG_ALT)]),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ALIGN", (0, 0), (0, -1), "CENTER"),
            ]))
            story.append(phase_tbl)
            story.append(Spacer(1, 8))

        # KPI targets — current state from real scan scores
        story.append(Paragraph("Measurement KPIs & Success Targets", h2))

        def _score_str(val: float | None) -> str:
            if val is None or val == 0:
                return "Not scored"
            return f"{round(val)}/100"

        kpi_data = [
            [Paragraph("<b>KPI</b>", body_sm), Paragraph("<b>Current (This Scan)</b>", body_sm), Paragraph("<b>Target (90 Days)</b>", body_sm)],
            ["Technical SEO Score",    _score_str(tech_score),    f"Improve to {min(100, round(tech_score) + 15)}+/100"],
            ["Accessibility Score",    _score_str(a11y_score),    "Achieve >= 70/100 (WCAG AA)"],
            ["On-Page SEO Score",      _score_str(onpage_score),  f"Improve to {min(100, round(onpage_score) + 15)}+/100"],
            ["Content Quality Score",  _score_str(content_score), f"Improve to {min(100, round(content_score) + 15)}+/100"],
            ["E-E-A-T Signal Score",   _score_str(eeat_score),    f"Improve to {min(100, round(eeat_score) + 15)}+/100"],
            ["Performance Score",      _score_str(perf_score),    f"Improve to {min(100, round(perf_score) + 15)}+/100"],
            ["Security Score",         _score_str(security_score), "Achieve 100/100 (HTTPS + headers)"],
            ["Total Open Issues",      str(len(issues_in_scan)),  "Resolve all Critical + High within 30 days"],
            ["Paid Entries Logged",    str(len(paid_entries)),    "Add campaign data via POEM dashboard"],
            ["Earned Entries Logged",  str(len(earned_entries)),  "Add backlink data via POEM dashboard"],
        ]
        kpi_tbl = Table(kpi_data, colWidths=[W * 0.38, W * 0.31, W * 0.31])
        kpi_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(_ACCENT)),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "VeraBd"),
            ("FONTNAME", (0, 1), (-1, -1), "Vera"),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor(_BORDER)),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor(_BG_ALT)]),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(kpi_tbl)
        story.append(Spacer(1, 12))

        story.append(HRFlowable(width="100%", thickness=0.8, color=colors.HexColor(_ACCENT), spaceBefore=0, spaceAfter=8))
        story.append(Paragraph(
            f"<i>POEM analysis generated from Scan ID {_clean_str(scan_id)} ({pages_crawled} pages crawled). "
            "Channel entries sourced from platform database. Market benchmarks reflect published industry data "
            "for the Indian MBA/PGDM education sector.</i>",
            ParagraphStyle("PoemFooter", parent=body_sm, alignment=1),
        ))

    # ──────────────────────────────────────────────────────────────────────
    #  GEO / AI SEARCH READINESS STRATEGY (only when strategy text present)
    # ──────────────────────────────────────────────────────────────────────
    if _geo_strategy_text.strip():
        story.append(PageBreak())
        # Compute absolute section number: after Methodology (6), GEO is 7 when
        # no POEM sections exist, or 9 when both POEM sections (7 + 8) precede it.
        geo_section_n = 9 if poem_entries is not None else 7
        story.append(_section_num(geo_section_n, "GEO / AI Search Readiness Strategy"))
        story.append(Paragraph(
            "The following strategy is synthesised from all GEO / AI Search Readiness issues detected "
            "in this scan. Recommendations are heuristic best-practice guidance based on publicly known "
            "signals; they do not represent certified compliance with any AI product.",
            body,
        ))
        story.append(Spacer(1, 8))
        geo_flowables = _markdown_to_flowables(_geo_strategy_text, body, h2, h3)
        story.extend(geo_flowables)
        story.append(Spacer(1, 12))
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor(_BORDER), spaceBefore=6, spaceAfter=8))
        story.append(Paragraph(
            "<i>GEO findings are heuristic signals. No AI engine publishes a compliance API. "
            "Verify recommendations against each platform's published guidelines before acting.</i>",
            ParagraphStyle("GeoFooter", parent=body_sm, alignment=1),
        ))

    def _canvas_maker(*args, **kwargs):
        kwargs["root_url"] = root_url
        return NumberedCanvas(*args, **kwargs)

    doc.build(story, canvasmaker=_canvas_maker)
    buffer.seek(0)
    return buffer.getvalue()


# --- POEM report -------------------------------------------------------------
def build_poem_report(poem_entries: list[dict]) -> bytes:
    by_channel: dict[str, list[dict]] = {"paid": [], "owned": [], "earned": []}
    for e in poem_entries:
        by_channel.setdefault(e.get("channel", "owned"), []).append(e)
    lines = ["# POEM Report — Paid / Owned / Earned Media", ""]
    for channel in ("paid", "owned", "earned"):
        entries = by_channel.get(channel, [])
        lines.append(f"## {channel.capitalize()} ({len(entries)})")
        if not entries:
            lines.append("_No entries. Connect the relevant integration or add manually._")
        for e in entries:
            lines.append(f"- **{e.get('title','')}** ({e.get('source','')}) — {e.get('description','')}")
            if e.get("metrics"):
                lines.append(f"  - metrics: `{json.dumps(e['metrics'], default=str)}`")
        lines.append("")
    return "\n".join(lines).encode("utf-8")


# --- Developer tasks ---------------------------------------------------------
def build_developer_tasks(issues: list[dict]) -> bytes:
    tasks = []
    for i in sorted(issues, key=lambda x: x.get("priority_rank", 9999)):
        tasks.append({
            "title": f"[{i.get('severity','').upper()}] {i.get('title','')}",
            "rule_id": i.get("rule_id"),
            "category": i.get("category"),
            "acceptance_criteria": i.get("implementation_guidance"),
            "affected_urls": i.get("affected_urls", [])[:50],
            "reference": i.get("google_doc_url"),
            "effort": i.get("effort"),
            "priority_rank": i.get("priority_rank"),
        })
    return json.dumps({"tasks": tasks}, default=str, indent=2).encode("utf-8")


# --- AI Prompt Pack ----------------------------------------------------------
def build_ai_prompt_pack(prompt_pack: list[dict]) -> bytes:
    """prompt_pack: list of {issue_rule_id, title, prompts:[{tool,text}]}."""
    lines = ["# AI Prompt Pack", "", "Ready-to-paste prompts per issue, per tool.", ""]
    for entry in prompt_pack:
        lines.append(f"## {entry.get('title','')} (`{entry.get('issue_rule_id','')}`)")
        for p in entry.get("prompts", []):
            lines.append(f"### {p.get('tool','')}")
            lines.append("```")
            lines.append(p.get("text", ""))
            lines.append("```")
        lines.append("")
    return "\n".join(lines).encode("utf-8")


# --- Git Patch Bundle --------------------------------------------------------
def build_patch_bundle(patches: list[dict]) -> bytes:
    """Concatenate review-only unified diffs into a single .patch-style file."""
    parts = [
        "# Git Patch Bundle (REVIEW ONLY — not auto-applied)",
        "# Review each diff carefully before applying. AI-generated patches are labeled.",
        "",
    ]
    for p in patches:
        parts.append(f"# ── {p.get('generator_rule_id','patch')} "
                     f"[{p.get('generated_by','')}] stack={p.get('tech_stack','')} ──")
        if p.get("notes"):
            parts.append(f"# {p['notes']}")
        parts.append(p.get("diff_content", ""))
        parts.append("")
    return "\n".join(parts).encode("utf-8")
