# API Routers: Issues & Users

> 25 nodes · cohesion 0.18

## Key Concepts

- **Website** (47 connections) — `backend/app/models/hierarchy.py`
- **Scan** (32 connections) — `backend/app/models/scan.py`
- **scans.py** (12 connections) — `backend/app/api/scans.py`
- **download_scan_pdf()** (10 connections) — `backend/app/api/scans.py`
- **update_issue_status()** (8 connections) — `backend/app/api/issues.py`
- **AsyncSession** (8 connections)
- **trigger_scan()** (8 connections) — `backend/app/api/scans.py`
- **get_geo_strategy()** (7 connections) — `backend/app/api/scans.py`
- **list_scan_issues()** (6 connections) — `backend/app/api/issues.py`
- **download_scan_csv()** (6 connections) — `backend/app/api/scans.py`
- **get_scan_category_scores()** (6 connections) — `backend/app/api/scans.py`
- **get_scan_pages()** (6 connections) — `backend/app/api/scans.py`
- **list_website_scans()** (6 connections) — `backend/app/api/scans.py`
- **alerts_db()** (6 connections) — `backend/tests/test_notifications_async.py`
- **issues.py** (5 connections) — `backend/app/api/issues.py`
- **get_issue()** (5 connections) — `backend/app/api/issues.py`
- **get_scan()** (5 connections) — `backend/app/api/scans.py`
- **AsyncSession** (3 connections)
- **scan.py** (3 connections) — `backend/app/models/scan.py`
- **User** (1 connections)
- **Issues Router: manages SEO issues and status lifecycle.** (1 connections) — `backend/app/api/issues.py`
- **Scans Router: manages scanning, status polling, and page details.** (1 connections) — `backend/app/api/scans.py`
- **Generate and return the GEO / AI Search Readiness strategy for a scan.** (1 connections) — `backend/app/api/scans.py`
- **A Scan is one crawl+audit run of a Website. Page is one crawled URL within it.** (1 connections) — `backend/app/models/scan.py`
- **BackgroundTasks** (1 connections)

## Relationships

- [Database Schemas](Database_Schemas.md) (30 shared connections)
- [Module: websites.py](Module-_websites.py.md) (20 shared connections)
- [Module: notifications.py](Module-_notifications.py.md) (9 shared connections)
- [Module: poem.py](Module-_poem.py.md) (6 shared connections)
- [Module: alerts.py](Module-_alerts.py.md) (4 shared connections)
- [Module: main.py](Module-_main.py.md) (3 shared connections)
- [Module: offset parameters.](Module-_offset_parameters.md) (3 shared connections)
- [Core Enums & Types](Core_Enums_%26_Types.md) (3 shared connections)
- [AI Gateway Orchestrator](AI_Gateway_Orchestrator.md) (2 shared connections)
- [Audit Plugins Base](Audit_Plugins_Base.md) (1 shared connections)
- [Module: builders.py](Module-_builders.py.md) (1 shared connections)
- [Module: Convert a simple markdown string to a list of ReportLab Flowables.      Handles:](Module-_Convert_a_simple_markdown_string_to_a_list_of_ReportLab_Flowables.______Handles-.md) (1 shared connections)

## Source Files

- `backend/app/api/issues.py`
- `backend/app/api/scans.py`
- `backend/app/models/hierarchy.py`
- `backend/app/models/scan.py`
- `backend/tests/test_notifications_async.py`

## Audit Trail

- EXTRACTED: 74 (38%)
- INFERRED: 121 (62%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*