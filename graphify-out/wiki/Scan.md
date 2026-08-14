# Scan

> God node · 32 connections · `backend/app/models/scan.py`

**Community:** [API Routers: Issues & Users](API_Routers-_Issues_%26_Users.md)

## Connections by Relation

### calls
- trigger_scan() `INFERRED`
- alerts_db() `INFERRED`
- _create_scheduled_scan() `INFERRED`

### contains
- scan.py `EXTRACTED`

### indirect_call
- evaluate_scan_alerts() `INFERRED`
- download_scan_pdf() `INFERRED`
- _execute_scan() `INFERRED`
- update_issue_status() `INFERRED`
- get_geo_strategy() `INFERRED`
- list_scan_issues() `INFERRED`
- list_website_scans() `INFERRED`
- get_scan_category_scores() `INFERRED`
- get_scan_pages() `INFERRED`
- download_scan_csv() `INFERRED`
- get_issue() `INFERRED`
- get_scan() `INFERRED`
- lifespan() `INFERRED`

### inherits
- Base `EXTRACTED`
- UUIDPKMixin `EXTRACTED`
- TimestampMixin `EXTRACTED`

### uses
- [Project](Project.md) `INFERRED`
- [Website](Website.md) `INFERRED`
- CompetitorSite `INFERRED`
- CategoryScore `INFERRED`
- PageNodeOut `INFERRED`
- Config `INFERRED`
- Issue `INFERRED`
- ActionPlanItem `INFERRED`
- ScanStatus `INFERRED`
- ScanTrigger `INFERRED`
- EvidenceArtifact `INFERRED`
- IssueStatusHistory `INFERRED`

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*