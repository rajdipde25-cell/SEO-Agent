# Shared Development Strategy (TODO.md)

This project uses a **Lead Architect + Specialist Teams** strategy to divide work between Claude (Lead Architect) and Antigravity (Implementation Specialist).

---

## 🚦 Strict Directory Ownership

### 1. Claude Code (Lead Architect & Core Engine)
Claude owns and modifies all core architectural, execution, and reasoning modules. **Antigravity must not modify these directories.**
```text
backend/app/audits/
backend/app/crawler/
backend/app/engine/
backend/app/ai/
backend/app/providers/
backend/app/evidence_store/
backend/app/recommendations/
backend/app/scoring/
backend/app/workers/
```

### 2. Antigravity (Gemini) (Implementation Specialist)
Antigravity owns UI dashboards, client-facing interfaces, and database mapping logic. **Claude must not modify these directories.**
```text
frontend/
backend/app/api/
backend/app/models/
backend/app/schemas/
backend/app/auth/
backend/app/admin/
```

---

## 🏁 Shared Contracts & Baseline (Claude defined/frozen)
*   **Database Schema & Models:** [backend/app/models/](file:///c:/Users/rajdi/OneDrive/Desktop/SEO%20Agent/backend/app/models/)
*   **API Response/Request Contracts:** [backend/app/schemas/](file:///c:/Users/rajdi/OneDrive/Desktop/SEO%20Agent/backend/app/schemas/)
*   **Intelligent AI Router & Gateway:** [backend/app/ai/providers/](file:///c:/Users/rajdi/OneDrive/Desktop/SEO%20Agent/backend/app/ai/providers/) (Completed & verified by tests)

---

## 🛠️ Development Phases

### Phase 2: Core Platform Parallel Build
*   **Claude:**
    *   [ ] Complete crawler-audit-scoring pipeline execution in `engine/`
    *   [ ] Complete background worker tasks in `workers/`
    *   [ ] Complete local evidence storage pathing in `evidence_store/`
*   **Antigravity (Gemini):**
    *   [x] Create initial Alembic database migration scripts from SQLAlchemy models.
    *   [x] Run the migration to establish database tables.
    *   [x] Implement the FastAPI REST API endpoints in `backend/app/api/` (websites, scans, issues, auth).
    *   [x] Bootstrap the React Frontend application: entry points, router, and query client.

### Phase 3: SEO Features & Advanced UI
*   **Claude:**
    *   [ ] Implement missing audit plugins (Accessibility, Security, CWV, Mobile, EEAT, Geo, etc.).
    *   [ ] Implement AI prompt recommendation and git patch engine.
*   **Antigravity (Gemini):**
    *   [x] Build Dashboard pages (scan summary widgets, issue tables).
    *   [x] Build Scan Details pages (link-graph visualization, issue lists, audit status).
    *   [x] Build Configuration & Settings page (AI provider setup forms).
    *   [x] Build Export and Auth pages.

### Phase 4: Testing, Polishing & Review
*   **Claude:**
    *   [ ] Run integration tests and execute code review on pull requests.
    *   [ ] Performance optimization.
*   **Antigravity (Gemini):**
    *   [x] API client validation and error handling.
    *   [x] Responsive layouts and CSS polishing.
    *   [x] Add backend unit tests for the FastAPI routers.

---

## ⚠️ Ground Rules
1. Claude is the architectural authority.
2. Antigravity never renames files, classes, APIs, or database models defined by Claude.
3. No file is edited by both AI systems simultaneously.
4. All communication happens through frozen interfaces (OpenAPI, Pydantic models, SQLAlchemy models, plugin interfaces).
