# Frontend Design System & Component Guide

This guide documents the design system, page routing, reusable UI components, and layout best practices implemented in the Website Intelligence Platform (WIP) React client.

---

## 🎨 Reusable Components

All components are located in `frontend/src/components/` and are strongly typed.

### 1. `ScoreCard.tsx`
Displays audit metrics, gauges progress trends, and supports loading states.
*   **Props:**
    *   `title: string` - Card heading labels.
    *   `value: string | number` - Primary numeric value.
    *   `maxValue?: number` - Total limit (e.g. 100).
    *   `trend?: number` - Percentage comparison value.
    *   `loading?: boolean` - Toggle loading pulse skeletons.

### 2. `SeverityBadge.tsx`
Renders pill-badges color-coded by issue severity.
*   **Categories:** `critical` (Red), `high` (Orange), `medium` (Amber), `low` (Green).

### 3. `DataTable.tsx`
Flexible data display grid with column-header sorting, pagination, and text matching query filters.

### 4. `DiffViewer.tsx`
Generates colorized Git code diff blocks. Added lines are colored green, and deleted lines are colored red.

---

## 📊 Visual Dashboard Widgets

Located in `frontend/src/components/widgets/`:
*   `SEOScoreGauge.tsx` - Animated circular SVG rating dials.
*   `CoreWebVitalsCard.tsx` - Performance metrics layout cards (LCP, FID, CLS).
*   `CrawlProgressTimeline.tsx` - Activity logging of historical operations.
*   `TrendCharts.tsx` - Recharts area graphs showing historical progression.
*   `GEOReadinessDashboard.tsx` - Localization latency grids.
*   `EEATDashboard.tsx` - Trust checklists.
*   `AccessibilityDashboard.tsx` - WCAG checklists.
*   `SecurityDashboard.tsx` - Header security checklists.
*   `AIProviderHealthDashboard.tsx` - Cost bar charts.

---

## 🌎 API-First Integration

All pages implement the following baseline checklist:
1.  **Attempt API Fetch:** Query the database backend first using the `apiRequest` wrapper.
2.  **Fallback to Seed Data:** If the database table is empty or the endpoint returns a 404/Connection Refused, fall back to high-fidelity mocks defined in `frontend/src/api/mockData.ts`.
3.  **Lifecycle States:** Always handle the loading, empty (placeholder warning), error (with retries), and success states gracefully.
