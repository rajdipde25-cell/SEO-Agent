# WIP: Website Intelligence Platform

An intelligent, vendor-agnostic website auditing and crawler gateway. It matches custom task requirements against registered AI client capabilities (OpenAI, Anthropic, Custom, MCP) and auto-routes models while compiling linking graphs and auditing SEO rules.

---

## 🚀 Key Features

*   **Intelligent Auto-Routing:** Capability-based model matching rather than static hard-coded priorities.
*   **Visual Topology maps:** Interactive 2D crawl graphs depicting internal linking networks and response states.
*   **Multi-tenant Organization Scopes:** Organization context checkpoints protecting resource views.
*   **Structured Auditing History:** Alert notification rule centers (`schedule_cron`) and custom status change audit logging.

---

## 📂 Project Structure

```text
├── backend/                  # FastAPI Application
│   ├── alembic/              # Database migration scripts
│   ├── app/
│   │   ├── api/              # API REST routers (auth, websites, scans, notifications)
│   │   ├── core/             # Base configurations and security helpers
│   │   ├── models/           # SQLAlchemy models
│   │   ├── schemas/          # Pydantic schemas
│   │   └── ai/               # Gateway routers & provider clients
│   └── tests/                # Automated Pytest Suite
└── frontend/                 # React / Vite Application
    ├── src/
    │   ├── api/              # API fetch client wrappers
    │   ├── components/       # Shared Sidebar and UI components
    │   ├── pages/            # Dashboard, ScanDetail, Settings, Notifications, Login
    │   └── main.tsx          # React application mount
```

---

## 🛠️ Getting Started

To get the platform running locally, consult the step-by-step guides in the `docs/` folder:
*   [docs/installation.md](file:///c:/Users/rajdi/OneDrive/Desktop/SEO%20Agent/docs/installation.md) – Local installation and migration setup.
*   [docs/architecture.md](file:///c:/Users/rajdi/OneDrive/Desktop/SEO%20Agent/docs/architecture.md) – Multi-agent routing topologies and models.
*   [docs/api.md](file:///c:/Users/rajdi/OneDrive/Desktop/SEO%20Agent/docs/api.md) – REST API routes reference.
*   [docs/plugin_sdk.md](file:///c:/Users/rajdi/OneDrive/Desktop/SEO%20Agent/docs/plugin_sdk.md) – Plugin templates and custom rule development.
