# Graph Report - .  (2026-07-12)

## Corpus Check
- 252 files · ~104,624 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 1685 nodes · 3634 edges · 159 communities (131 shown, 28 thin omitted)
- Extraction: 80% EXTRACTED · 20% INFERRED · 0% AMBIGUOUS · INFERRED: 720 edges (avg confidence: 0.66)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- Audit Discovery & Settings
- Core Enums & Types
- POEM Entry Builder
- AI Gateway Orchestrator
- Audit Plugins Base
- Frontend API Queries
- Frontend Backlink Gap UI
- Frontend Authentication Client
- Database Schemas
- Orchestrator Execution Context
- LLM Providers Base
- HTTP Client & Network Util
- Frontend Scan & Poem Custom Hooks
- API Routers: Issues & Users
- AI Provider Health Check
- Module: .from_dict()
- Module: tsconfig.json
- Group: App Component
- Module: content_quality.py
- Module: eeat.py
- Module: discovery.py
- Module: App.tsx
- Module: auth.py
- Module: Dashboard.tsx
- Module: analytics.py
- Module: duplicate_content.py
- Module: scoring.py
- Module: native_seo.py
- Module: geo_ai_search.py
- Module: renderer.py
- Module: .is_configured()
- Module: react-query
- Module: deps.py
- Module: base.py
- Module: notifications.py
- Module: seo_data.py
- Module: main.py
- Module: react
- Module: onpage_seo.py
- Module: geo_strategy_agent.py
- Module: technical_seo.py
- Module: Deterministic render sampling — same URL always gets the same decision.      R
- Module: builders.py
- Module: AnalyticsCharts.tsx
- Module: websites.py
- Module: types.py
- Module: robots.py
- Module: tech_stack.py
- Module: Raw proof for a single Issue. Keep this concrete and inspectable —     a reviewe
- Module: patch_agent.py
- Module: mcp_client.py
- Module: gateway.py
- Module: notifications.py
- Module: fetcher.py
- Module: alerts.py
- Module: conftest.py
- Module: test_native_seo.py
- Module: search_essentials.py
- Module: .__init__()
- Module: custom.py
- Module: poem.py
- Module: local_seo.py
- Group: Authentication & JWT API Route
- Module: Competitors.tsx
- Module: tsconfig.node.json
- Module: ssrf_guard.py
- Module: sitemap.py
- Module: scheduler.py
- Module: test_discovery_concurrency.py
- Module: IssueDetail.tsx
- Module: env.py
- Module: competitor_benchmark.py
- Module: action_plan.py
- Module: Convert a simple markdown string to a list of ReportLab Flowables.      Handles:
- Module: Bitstream Vera fonts must be registered at import time.
- Module: scheduled.py
- Module: offset parameters.
- Module: js_rendering.py
- Module: test_phase2.py
- Module: test_security_config.py
- Group: scripts
- Module: db.py
- Module: .draw_page_number()
- Group: Celery Task Broker
- Group: Rebuilt Frontend Features List
- Module: package.json
- Module: playwright_test.py
- Group: Graphify Query Rule
- Group: Design System Guide Index
- Group: Backend App Container Service
- Group: AuditPlugin Abstract Base Inte
- Group: Main CSS Styles
- Module: __init__.py
- Module: __init__.py
- Module: __init__.py
- Module: __init__.py
- Module: __init__.py
- Module: __init__.py
- Module: __init__.py
- Module: __init__.py
- Module: __init__.py
- Module: celery_app.py
- Group: eslint
- Group: HTML Entry Document
- Module: test
- Group: tailwindcss
- Group: typescript
- Module: parser
- Group: vite
- Group: Backend Configuration Guide
- Group: Redis Cache Container Service
- Group: Card
- Group: DataTable Component
- Group: Frontend Configuration Guide
- Group: Multi-tenant Organization Scop
- Group: Structured Auditing History

## God Nodes (most connected - your core abstractions)
1. `Evidence` - 65 edges
2. `Project` - 47 edges
3. `Website` - 47 edges
4. `Severity` - 42 edges
5. `ORMBase` - 39 edges
6. `TechStack` - 36 edges
7. `apiRequest()` - 33 edges
8. `Scan` - 32 edges
9. `ScanContext` - 31 edges
10. `AuditPlugin` - 30 edges

## Surprising Connections (you probably didn't know these)
- `Login Page UI Screenshot` --conceptually_related_to--> `Login()`  [INFERRED]
  login_test.png → frontend/src/pages/Login.tsx
- `Create Account Link Option` --conceptually_related_to--> `Register()`  [INFERRED]
  login_filled.png → frontend/src/pages/Register.tsx
- `Login Page Screenshot (Filled)` --conceptually_related_to--> `Login()`  [INFERRED]
  login_filled.png → frontend/src/pages/Login.tsx
- `Intelligent Model Autoclass Routing System` --semantically_similar_to--> `Auto-Routing Model Matching Feature`  [INFERRED] [semantically similar]
  docs/architecture.md → README.md
- `main()` --references--> `Login Page UI Screenshot`  [EXTRACTED]
  playwright_test.py → login_test.png

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Docker Compose Application Infrastructure** — docker_compose_backend, docker_compose_db, docker_compose_redis [EXTRACTED 1.00]
- **Frontend Architecture and Design Documentation** — docs_frontend_guide_doc, frontend_docs_design_system_doc, frontend_docs_production_readiness_report [EXTRACTED 1.00]
- **System Core Design and Strategy** — readme_wip, docs_architecture_wip, todo_strategy [INFERRED 0.85]
- **User Authentication Flow** — recovery_login_tsx_login, recovery_register_tsx_register, recovery_app_tsx_protectedroute [INFERRED 0.95]
- **SEO Comparison Views** — recovery_auditcomparison_tsx_auditcomparison, recovery_competitorcomparison_tsx_competitorcomparison, recovery_scorecard_tsx_scorecard [INFERRED 0.85]
- **Workspace Settings Pages** — recovery_billing_tsx_billing, recovery_featureflags_tsx_featureflags, recovery_integrations_tsx_integrations [INFERRED 0.85]
- **Login UI Flow Components** — login_filled_login_screenshot, login_filled_ui_layout, login_filled_autofill_state, login_filled_registration_redirection [EXTRACTED 1.00]
- **Login Authentication UI Design Pattern** — login_test_login_page, login_test_card_layout, login_test_glassmorphism [INFERRED 0.85]

## Communities (159 total, 28 thin omitted)

### Community 0 - "Audit Discovery & Settings"
Cohesion: 0.06
Nodes (40): Import every module under app.audits.* (excluding this file) so         their @r, get_settings(), Application settings, loaded from environment / .env.  Every external integratio, Settings, ArtifactType, build_graph(), GraphSummary, _norm() (+32 more)

### Community 1 - "Core Enums & Types"
Cohesion: 0.07
Nodes (53): AIApiFormat, AIRoutingMode, AITaskType, POEMChannel, POEMSource, Shared enums used across models, audit plugins, the AI layer, and the API.  Kept, ScanStatus, ScanTrigger (+45 more)

### Community 2 - "POEM Entry Builder"
Cohesion: 0.07
Nodes (50): _build_earned_entries_safe(), build_owned_entries(), POEMEntryDraft, POEM = Paid / Owned / Earned media framework (the real marketing framework, not, Derive OWNED-media POEM entries from measurable owned-asset health.      One ent, build_earned_entries(), _compute_defaults(), _enrich_web_results_with_jina() (+42 more)

### Community 3 - "AI Gateway Orchestrator"
Cohesion: 0.12
Nodes (41): build_ai_prompt(), build_prompt_pack(), _coerce_stack(), enrich_issue_guidance(), generate_ai_patch(), generate_geo_strategy(), Any, AI layer public API.  The ONE module the rest of the app imports for AI features (+33 more)

### Community 4 - "Audit Plugins Base"
Cohesion: 0.06
Nodes (30): AccessibilityPlugin, Accessibility audit — surfaces real WCAG violations from axe-core.  The renderer, AuditPlugin, Issue, PluginRegistry, The audit plugin contract.  Every category (Technical SEO, On-Page SEO, Content, Analyze `context` and return the Issues found. Must not raise for         "no is, Discovers and holds AuditPlugin implementations.      Convention: each category (+22 more)

### Community 5 - "Frontend API Queries"
Cohesion: 0.08
Nodes (40): useBacklinks(), useDomainHistory(), useDomainOverview(), useKeywordRankings(), useNotificationLogs(), useNotificationRules(), AIProviderConfig, BacklinkGap (+32 more)

### Community 6 - "Frontend Backlink Gap UI"
Cohesion: 0.18
Nodes (23): useOnPageCheck(), ApiProblem, UUID, gapColumns, gapColumns, is503(), OnPageCheckSection(), PositionTrackingSection() (+15 more)

### Community 7 - "Frontend Authentication Client"
Cohesion: 0.10
Nodes (28): authHeaders(), clearSession(), login(), parseResponse(), register(), storeSession(), AuthToken, User (+20 more)

### Community 8 - "Database Schemas"
Cohesion: 0.14
Nodes (33): Config, PageNodeOut, BaseModel, IssueStatus, PatchGeneratedBy, PatchStatus, BacklinkRecord, DomainMetric (+25 more)

### Community 9 - "Orchestrator Execution Context"
Cohesion: 0.10
Nodes (23): Issue, Everything a plugin needs to run, assembled by the orchestrator before     any p, ScanContext, dedup_cap(), header_get(), is_html_page(), page_url(), Any (+15 more)

### Community 10 - "LLM Providers Base"
Cohesion: 0.11
Nodes (16): ChatMessage, ChatResult, LLMProvider, ProviderHealth, LLMProvider — the interface every AI backend (official API, OpenAI-/ Anthropic-c, Implemented by each concrete client in app.ai.providers.clients.*, Single-shot completion. Raise ProviderError on failure., Optional. Default falls back to non-streaming chat() and yields once. (+8 more)

### Community 11 - "HTTP Client & Network Util"
Cohesion: 0.09
Nodes (14): get_http_client(), AsyncClient, Process-lifetime shared httpx.AsyncClient for outbound integration calls.  Integ, ChromeUXReport, PageSpeedInsights, PageSpeed Insights + Chrome UX Report integrations.  Real HTTP clients against G, GitHubIntegration, GitLabIntegration (+6 more)

### Community 12 - "Frontend Scan & Poem Custom Hooks"
Cohesion: 0.14
Nodes (22): downloadFile(), useCreatePoemEntry(), useDeletePoemEntry(), useGeoStrategy(), useIssues(), usePages(), usePoemEntries(), useScans() (+14 more)

### Community 13 - "API Routers: Issues & Users"
Cohesion: 0.18
Nodes (22): get_issue(), list_scan_issues(), AsyncSession, User, Issues Router: manages SEO issues and status lifecycle., update_issue_status(), download_scan_csv(), download_scan_pdf() (+14 more)

### Community 14 - "AI Provider Health Check"
Cohesion: 0.12
Nodes (20): AIProviderConfig, get_now(), is_healthy(), datetime, Circuit Breaker & Provider Health Tracking.  Keeps track of consecutive request, Increment consecutive failures and trip the breaker if threshold is hit., Check if the circuit breaker is closed (healthy) or if cooldown has expired., record_failure() (+12 more)

### Community 15 - "Module: .from_dict()"
Cohesion: 0.13
Nodes (19): get_client_class(), get_provider(), invalidate_provider(), Any, Registry for dynamic resolution and instantiation of AI providers., Dynamically resolve and import client class based on api_format., Get or instantiate the LLMProvider for a given AIProviderConfig model., Evict a provider from the cache (e.g. if it was updated or deleted). (+11 more)

### Community 16 - "Module: tsconfig.json"
Cohesion: 0.09
Nodes (22): compilerOptions, allowJs, allowSyntheticDefaultImports, esModuleInterop, forceConsistentCasingInFileNames, isolatedModules, jsx, lib (+14 more)

### Community 17 - "Group: App Component"
Cohesion: 0.17
Nodes (23): App Component, ProtectedRoute Component, QueryClient Instance, AuditComparison Page, Billing Page, Breadcrumbs Component, CompetitorComparison Page, Dashboard Page (+15 more)

### Community 18 - "Module: content_quality.py"
Cohesion: 0.20
Nodes (16): _content_date(), ContentQualityAuditPlugin, _dedup_urls(), _jaccard(), _jsonld_nodes(), _parse_date(), Any, datetime (+8 more)

### Community 19 - "Module: eeat.py"
Cohesion: 0.23
Nodes (15): context_root(), _dedup_urls(), EEATAuditPlugin, _has_author_signal(), _has_review_signal(), _is_content_page(), _is_http_url(), _jsonld_nodes() (+7 more)

### Community 20 - "Module: discovery.py"
Cohesion: 0.17
Nodes (20): _compute_link_graph_metrics(), _extract_from_soup(), _extract_security_headers(), _extract_structured_data(), _extract_visible_text(), _get_meta_content(), _looks_like_html(), _normalize_url() (+12 more)

### Community 21 - "Module: App.tsx"
Cohesion: 0.09
Nodes (17): AIStudio, Analytics, Audits, Competitors, Dashboard, IssueDetail, Issues, LinkGraph (+9 more)

### Community 22 - "Module: auth.py"
Cohesion: 0.22
Nodes (19): Config, get_me(), login(), AsyncSession, BaseModel, Depends, User, Authentication Router: handles user registration, JWT logins, and auth dependenc (+11 more)

### Community 23 - "Module: Dashboard.tsx"
Cohesion: 0.19
Nodes (18): apiRequest(), useAddProvider(), useCreateProject(), useCreateWebsite(), useDeleteProvider(), useDeleteWebsite(), useKeywordPositionHistory(), useProjects() (+10 more)

### Community 24 - "Module: analytics.py"
Cohesion: 0.21
Nodes (19): get_backlink_gap(), get_domain_history(), get_domain_overview(), get_keyword_gap(), get_keyword_position_history(), _get_owned_website(), _is_stale(), list_backlinks() (+11 more)

### Community 25 - "Module: duplicate_content.py"
Cohesion: 0.27
Nodes (14): _canonical_note(), _dedup_urls(), DuplicateContentAuditPlugin, _group_shares_canonical(), _hash(), _jaccard(), _normalized_text(), Issue (+6 more)

### Community 26 - "Module: scoring.py"
Cohesion: 0.20
Nodes (18): CategoryScoreResult, compute_composite_scores(), deduction_for(), normalize_category(), Transparent, versioned scoring.  Design goals (per platform requirements): every, Score every category that has issues, plus every category in     `known_categori, Minimal issue view scoring needs — decouples scoring from the ORM/dataclass., Score a single category from its issues, with a fully transparent breakdown. (+10 more)

### Community 27 - "Module: native_seo.py"
Cohesion: 0.17
Nodes (19): _domain(), fetch_backlink_gap(), fetch_backlinks(), fetch_domain_overview(), fetch_keyword_gap(), fetch_keyword_rankings(), fetch_onpage_check(), AsyncSession (+11 more)

### Community 28 - "Module: geo_ai_search.py"
Cohesion: 0.27
Nodes (13): _dedup_urls(), _first_sentence(), GeoAISearchAuditPlugin, _jsonld_nodes(), _page_topic_terms(), Issue, GEO / AI Search Readiness audit plugin.  GEO (Generative Engine Optimization) he, _schema_name_terms() (+5 more)

### Community 29 - "Module: renderer.py"
Cohesion: 0.22
Nodes (18): _as_float(), _capture_mobile_screenshot(), _collect_timing_metrics(), Any, Playwright-based rendering: JS-executed HTML, screenshots, network trace, best-e, Separate short-lived mobile context so the desktop render's DOM/state     isn't, Best-effort CWV approximations via Navigation Timing + the     PerformanceObserv, Render `url` in a fresh browser context, collecting rendered HTML,     desktop + (+10 more)

### Community 30 - "Module: .is_configured()"
Cohesion: 0.20
Nodes (8): Cloudflare, DataForSEO, Domain-level ranking/traffic overview. Note: DataForSEO's actual         endpoin, Per-record backlinks. backlinks/summary/live only returns aggregate         coun, Compare two domains' organic keyword sets (SEMrush's "Keyword Gap").          in, Referring domains linking to one or more of `targets` (SEMrush's         "Backli, Live single-page on-page audit (title/meta, checks, content         metrics, pag, mock_dataforseo()

### Community 31 - "Module: react-query"
Cohesion: 0.11
Nodes (19): clsx, dependencies, clsx, lucide-react, react, react-dom, react-force-graph-2d, react-router-dom (+11 more)

### Community 32 - "Module: deps.py"
Cohesion: 0.14
Nodes (16): get_current_org_id(), get_current_user(), AsyncSession, Depends, User, Common dependencies for API routing (Authentication and Organization contexts)., Resolve the organization the user belongs to from the JWT token or DB., create_access_token() (+8 more)

### Community 33 - "Module: base.py"
Cohesion: 0.17
Nodes (10): Integration, IntegrationRegistry, IntegrationStatus, Settings, Integration framework.  Every external integration is OPTIONAL. Each declares wh, True only when all required credentials/config are present., register_integration(), all_integration_statuses() (+2 more)

### Community 34 - "Module: notifications.py"
Cohesion: 0.18
Nodes (8): DiscordWebhook, Notification integrations: SMTP email, Slack webhook, Discord webhook.  Used by, SendResult, SlackWebhook, SMTPEmail, MonkeyPatch, Regression test for the event-loop-blocking fix in `evaluate_scan_alerts`.  Befo, test_alert_dispatch_does_not_block_event_loop()

### Community 35 - "Module: seo_data.py"
Cohesion: 0.11
Nodes (7): Ahrefs, BingWebmaster, GoogleAnalytics4, GoogleSearchConsole, Optional SEO / analytics data providers.  These enhance reports and auto-populat, Query the Search Analytics API. Requires a user-authorized OAuth         access_, Semrush

### Community 36 - "Module: main.py"
Cohesion: 0.13
Nodes (12): lifespan(), FastAPI Application Entrypoint., Startup: mark any scans that were interrupted mid-run as FAILED., Health check endpoint for the API service., root(), Unit tests for the FastAPI REST API endpoints., Test the root health check endpoint., Test register, login, project creation, and website creation flow. (+4 more)

### Community 37 - "Module: react"
Cohesion: 0.12
Nodes (17): autoprefixer, eslint-plugin-react-hooks, devDependencies, autoprefixer, eslint-plugin-react-hooks, postcss, @types/react, @types/react-dom (+9 more)

### Community 38 - "Module: onpage_seo.py"
Cohesion: 0.35
Nodes (7): _dedup_urls(), _has_heading_skip(), OnPageSEOAuditPlugin, Issue, On-Page SEO audit plugin.  Page-level content/markup checks: titles, meta descri, _status_class(), _truncation_note()

### Community 39 - "Module: geo_strategy_agent.py"
Cohesion: 0.14
Nodes (14): _deterministic_strategy(), generate_strategy(), Any, GEO Strategy agent: synthesizes a Generative-Engine-Optimization strategy from t, Return a GEO strategy doc. AI-enhanced when available, else deterministic., enrich_guidance(), Any, Recommendation agent: optionally enriches an issue's remediation advice using th (+6 more)

### Community 40 - "Module: technical_seo.py"
Cohesion: 0.40
Nodes (6): _dedup_urls(), Issue, Technical SEO audit plugin.  Deterministic, crawl-graph-and-status-code-level ch, _status_class(), TechnicalSEOAuditPlugin, _truncation_note()

### Community 41 - "Module: Deterministic render sampling — same URL always gets the same decision.      R"
Cohesion: 0.12
Nodes (8): Deterministic render sampling — same URL always gets the same decision.      R, _should_render(), _should_render determinism and boundary conditions., Root page must always be rendered regardless of sample_rate., Sitemap-seeded pages must always be rendered., Same URL must always get the same render decision., At 50% sample rate, different URLs should not all resolve identically., TestRenderSampling

### Community 42 - "Module: builders.py"
Cohesion: 0.13
Nodes (12): build_ai_prompt_pack(), build_issues_csv(), build_patch_bundle(), build_poem_report(), _esc(), _html_report(), Any, Report/export builders.  Pure data-in -> bytes/str-out functions. They accept pl (+4 more)

### Community 43 - "Module: AnalyticsCharts.tsx"
Cohesion: 0.12
Nodes (13): AuthorityTrendChart, AXIS_TICK, BacklinkFollowChart, DomainRatingChart, DR_BUCKETS, FOLLOW_COLORS, KeywordPositionChart, KeywordPositionTrendChart (+5 more)

### Community 44 - "Module: websites.py"
Cohesion: 0.29
Nodes (13): add_competitor(), create_project(), create_website(), delete_competitor(), delete_website(), get_website(), list_competitors(), list_projects() (+5 more)

### Community 45 - "Module: types.py"
Cohesion: 0.32
Nodes (14): CrawlConfig, CrawlResult, _CrawlState, PageScreenshots, _QueueItem, Raw screenshot bytes for one rendered page, keyed by the page's final     URL i, HeadingRecord, ImageRecord (+6 more)

### Community 46 - "Module: robots.py"
Cohesion: 0.17
Nodes (12): fetch_robots_policy(), get_sitemap_urls(), is_allowed(), _looks_like_url(), AsyncClient, robots.txt fetching and parsing.  Exposes a small, dependency-light wrapper arou, Stateless convenience: parse `robots_txt` inline and check `url`.      Prefer `R, Extract `Sitemap:` directive values from raw robots.txt content.      Tolerates (+4 more)

### Community 47 - "Module: tech_stack.py"
Cohesion: 0.30
Nodes (14): _check_angular(), _check_nextjs(), _check_react(), _check_shopify(), _check_vue_nuxt(), _check_webflow(), _check_wordpress(), _detect_from_page() (+6 more)

### Community 48 - "Module: Raw proof for a single Issue. Keep this concrete and inspectable —     a reviewe"
Cohesion: 0.42
Nodes (7): Evidence, Raw proof for a single Issue. Keep this concrete and inspectable —     a reviewe, _dedup_urls(), InternalLinkingAuditPlugin, Issue, Internal Linking audit plugin.  Checks built directly on the link-graph metrics, _truncation_note()

### Community 49 - "Module: patch_agent.py"
Cohesion: 0.21
Nodes (11): generate_patch_diff(), Any, Patch agent: AI-assisted generation of a *review-only* unified diff for issues t, Return a unified diff string, or None if unavailable/declined., issue_to_context(), issues_summary_context(), Any, Builds compact, safe LLM context from audit data.  Two rules enforced here:   1. (+3 more)

### Community 50 - "Module: mcp_client.py"
Cohesion: 0.23
Nodes (7): ProviderError, Raised for any provider-side failure (timeout, rate limit, 5xx, bad     response, MCPClientProvider, Any, MCP client wrapper exposing model-invoking tools as standard LLMProvider instanc, Wraps an MCP server's completion/chat tool as an LLMProvider., Call a tool on the MCP server via JSON-RPC or direct HTTP.

### Community 51 - "Module: gateway.py"
Cohesion: 0.18
Nodes (9): _estimate_cost(), _log_usage(), Universal AI Gateway: coordinates task routing, execution, retries, and usage lo, Persist an AI usage log in its own independent transaction.      Opens a separat, _log_usage must open its own session and never touch the caller's session., _log_usage no longer accepts a db parameter in its signature., _log_usage signature matches the expected standalone contract., _log_usage calls AsyncSessionLocal() independently of any external session. (+1 more)

### Community 52 - "Module: notifications.py"
Cohesion: 0.27
Nodes (11): create_rule(), delete_rule(), list_notification_logs(), list_rules_for_website(), AsyncSession, Notifications Router: CRUD operations for alert rules and history logs., update_rule(), NotificationRule (+3 more)

### Community 53 - "Module: fetcher.py"
Cohesion: 0.18
Nodes (7): _elapsed_ms(), Fetcher, FetchResult, Raw (pre-JS) HTTP fetch layer built on httpx.  Responsible for: following redire, Outcome of a single raw fetch, already shaped close to PageRecord's     raw-HTTP, Async HTTP client wrapper with a bounded concurrency semaphore.      One `Fetche, Fetch `url`, following redirects manually so `redirect_chain`         captures e

### Community 54 - "Module: alerts.py"
Cohesion: 0.21
Nodes (11): evaluate_scan_alerts(), _overall_health(), Alert evaluation: after a scan completes, compare it against the previous scan a, Evaluate + dispatch. Returns a summary dict (also useful for tests)., _evidence_to_dicts(), _execute_scan(), _persist(), Website (+3 more)

### Community 55 - "Module: conftest.py"
Cohesion: 0.15
Nodes (8): db_session(), event_loop(), AsyncSession, Shared pytest configuration and database fixtures., Create an instance of the default event loop for each test case., Provide a transactional in-memory SQLite database session for unit tests., SQLiteCompatibleArray, PG_ARRAY

### Community 56 - "Module: test_native_seo.py"
Cohesion: 0.24
Nodes (12): _make_website(), MonkeyPatch, Native SEO analytics: verifies fetch_* upsert-in-place (no duplicate rows on a s, Unlike KeywordRanking (upserted in place), KeywordPositionHistory     accumulate, DomainMetric is a history table: every successful fetch inserts a new     snapsh, test_fetch_backlink_gap_classifies_each_domain(), test_fetch_domain_overview_inserts_new_snapshot_each_call(), test_fetch_keyword_gap_classifies_each_keyword() (+4 more)

### Community 57 - "Module: search_essentials.py"
Cohesion: 0.42
Nodes (6): _dedup_urls(), _extract_text(), Issue, Google Search Essentials compliance audit plugin.  A checklist mapped directly t, SearchEssentialsAuditPlugin, _truncation_note()

### Community 58 - "Module: .__init__()"
Cohesion: 0.18
Nodes (4): Capabilities, Capability descriptors used by the intelligent routing engine.  Every configured, What a task type needs vs merely prefers. `required` capabilities     exclude a, TaskCapabilityRequirement

### Community 59 - "Module: custom.py"
Cohesion: 0.27
Nodes (4): CustomProvider, Any, Custom LLM Provider Client with configurable request templates and response JSON, Client for fully custom endpoints, using templates and paths.

### Community 60 - "Module: poem.py"
Cohesion: 0.33
Nodes (8): create_website_poem_entry(), delete_poem_entry(), download_website_poem_report(), list_website_poem_entries(), AsyncSession, POEM Router: manages Paid, Owned, and Earned Media entries., POEMEntry, Paid / Owned / Earned Media tracking — the real POEM framework.  Distinct from t

### Community 61 - "Module: local_seo.py"
Cohesion: 0.20
Nodes (7): LocalSeoPlugin, Issue, Local SEO audit.  Heuristic signals for local-business readiness: LocalBusiness/, _iter_types(), Structured-data / schema.org validation.  Reads PageRecord.structured_data (extr, Yield (type, item_dict) from mixed extruct output (json-ld/microdata)., SchemaValidationPlugin

### Community 62 - "Group: Authentication & JWT API Route"
Cohesion: 0.20
Nodes (10): Authentication & JWT API Routes, API Routes Guide, Scans & Audits REST APIs, Database Scoped Multi-Tenancy Scope, Intelligent Model Autoclass Routing System, Architecture Document Overview, Auto-Routing Model Matching Feature, Backend FastAPI and Frontend React Structure (+2 more)

### Community 63 - "Module: Competitors.tsx"
Cohesion: 0.24
Nodes (9): useAddCompetitor(), useBacklinkGap(), useCompetitors(), useKeywordGap(), BacklinkGapSection(), is503(), is503(), KeywordGapSection() (+1 more)

### Community 64 - "Module: tsconfig.node.json"
Cohesion: 0.20
Nodes (9): compilerOptions, allowSyntheticDefaultImports, composite, module, moduleResolution, strict, include, eslint.config.js (+1 more)

### Community 65 - "Module: ssrf_guard.py"
Cohesion: 0.31
Nodes (8): block_private_network_requests(), BlockedURLError, _is_disallowed_ip(), SSRF guard for outbound requests to attacker-influenceable URLs (crawl targets,, Raised when a request targets a disallowed (private/internal) address., httpx `request` event hook: raise `BlockedURLError` (a     `httpx.RequestError`, _resolve_host_ips(), Request

### Community 66 - "Module: sitemap.py"
Cohesion: 0.36
Nodes (8): _fetch_bytes(), _fetch_recursive(), fetch_sitemap_urls(), _parse_xml(), AsyncClient, XML sitemap fetching and parsing, including recursive sitemap indexes.  Delibera, Fetch `sitemap_url` and return every page URL it (transitively) lists.      Hand, _Element

### Community 67 - "Module: scheduler.py"
Cohesion: 0.31
Nodes (8): _load_rules(), _parse_cron(), Celery Beat schedule registration from NotificationRule rows.  On worker/beat st, Parse a 5-field cron string into a Celery crontab., Build and install the beat schedule. Returns the schedule dict (also for     ins, _register_schedules(), sync_beat_schedule(), crontab

### Community 68 - "Module: test_discovery_concurrency.py"
Cohesion: 0.42
Nodes (8): _linear_link_graph_html(), _make_fake_fetcher(), _patch_network(), MonkeyPatch, Regression + benchmark tests for the crawl concurrency fix.  Before the fix, `ru, Root page links to `n_children` independent leaf pages with no further     outbo, test_concurrency_does_not_change_crawl_results(), test_higher_concurrency_is_substantially_faster()

### Community 69 - "Module: IssueDetail.tsx"
Cohesion: 0.28
Nodes (7): useIssue(), useUpdateIssueStatus(), EvidenceBlock(), isExternalUrl(), IssueDetail(), IssueDetailContent(), Issues()

### Community 70 - "Module: env.py"
Cohesion: 0.33
Nodes (3): do_run_migrations(), run_migrations_online(), Connection

### Community 71 - "Module: competitor_benchmark.py"
Cohesion: 0.38
Nodes (5): CompetitorBenchmarkPlugin, _fetch_competitor(), Issue, Competitor benchmarking.  Compares the audited site's homepage against each comp, _surface_signals_from_html()

### Community 72 - "Module: action_plan.py"
Cohesion: 0.48
Nodes (6): build_action_plan(), PlanInput, PlanItem, _priority_score(), Prioritized action plan generation.  Ranks issues by an explainable priority sco, Return ranked PlanItems (rank 1 = do first). A quick win = high priority     ach

### Community 73 - "Module: Convert a simple markdown string to a list of ReportLab Flowables.      Handles:"
Cohesion: 0.29
Nodes (6): build_pdf(), _effort_label(), _grade(), _markdown_to_flowables(), Convert a simple markdown string to a list of ReportLab Flowables.      Handles:, build_pdf must not corrupt accented characters in the output bytes.

### Community 74 - "Module: Bitstream Vera fonts must be registered at import time."
Cohesion: 0.38
Nodes (3): _clean_str(), Bitstream Vera fonts must be registered at import time., TestReportLabUnicode

### Community 75 - "Module: scheduled.py"
Cohesion: 0.33
Nodes (6): _create_scheduled_scan(), evaluate_alerts(), Scheduled / monitoring Celery tasks.  Kept intentionally small and stable: the h, Create a SCHEDULED scan row and enqueue the normal scan job., Evaluate notification rules against a finished scan (score drop /     critical i, trigger_scheduled_scan()

### Community 77 - "Module: js_rendering.py"
Cohesion: 0.40
Nodes (4): JsRenderingPlugin, Issue, JavaScript-rendering audit.  Compares the raw (pre-JS) HTML against the Playwrig, _visible_len()

### Community 80 - "Group: scripts"
Cohesion: 0.33
Nodes (6): scripts, build, dev, lint, preview, test

### Community 81 - "Module: db.py"
Cohesion: 0.40
Nodes (4): get_db(), AsyncSession, Async SQLAlchemy engine/session setup., FastAPI dependency yielding a request-scoped session.

### Community 83 - "Group: Celery Task Broker"
Cohesion: 0.40
Nodes (5): Celery Task Broker, FastAPI Framework, Backend Python Requirements, Backend Local Virtualenv Setup, Local Setup Instructions Guide

### Community 84 - "Group: Rebuilt Frontend Features List"
Cohesion: 0.40
Nodes (5): Rebuilt Frontend Features List, Frontend Release Validation, Antigravity Directory Ownership Interfaces, Claude Directory Ownership Core Modules, Architect & Specialist Strategy division

### Community 85 - "Module: package.json"
Cohesion: 0.40
Nodes (4): name, private, type, version

### Community 86 - "Module: playwright_test.py"
Cohesion: 0.40
Nodes (4): Center-aligned Glassmorphism Card Layout, Glassmorphism Aesthetic, Login Page UI Screenshot, main()

### Community 87 - "Group: Graphify Query Rule"
Cohesion: 0.50
Nodes (4): Graphify Query Rule, Graphify Rules, Graphify Pipeline Execution, Graphify Workflow Definition

### Community 88 - "Group: Design System Guide Index"
Cohesion: 0.50
Nodes (4): Design System Guide Index, ScoreCard Typings Component, Watery low saturation styling guidelines, Frontend Design Stylebook

### Community 93 - "Group: Backend App Container Service"
Cohesion: 1.00
Nodes (3): Backend App Container Service, Postgres Database Container Service, Docker Compose Definition

### Community 94 - "Group: AuditPlugin Abstract Base Inte"
Cohesion: 0.67
Nodes (3): AuditPlugin Abstract Base Interface, Plugin SDK Reference Manual, Starter MetadataTitlePlugin Implementation

### Community 95 - "Group: Main CSS Styles"
Cohesion: 0.67
Nodes (3): Main CSS Styles, HTML Root Template, Tailwind Severity Colors

## Knowledge Gaps
- **144 isolated node(s):** `name`, `private`, `version`, `type`, `dev` (+139 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **28 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Severity` connect `Audit Plugins Base` to `Audit Discovery & Settings`, `Core Enums & Types`, `Module: onpage_seo.py`, `Module: competitor_benchmark.py`, `Module: technical_seo.py`, `Orchestrator Execution Context`, `Module: action_plan.py`, `Database Schemas`, `Module: js_rendering.py`, `Module: Raw proof for a single Issue. Keep this concrete and inspectable —     a reviewe`, `Module: content_quality.py`, `Module: eeat.py`, `Module: duplicate_content.py`, `Module: scoring.py`, `Module: geo_ai_search.py`, `Module: local_seo.py`, `Module: search_essentials.py`?**
  _High betweenness centrality (0.138) - this node is a cross-community bridge._
- **Why does `ScanResult` connect `Audit Discovery & Settings` to `POEM Entry Builder`, `AI Gateway Orchestrator`, `Audit Plugins Base`, `Module: types.py`, `Module: alerts.py`?**
  _High betweenness centrality (0.083) - this node is a cross-community bridge._
- **Why does `TechStack` connect `AI Gateway Orchestrator` to `Audit Discovery & Settings`, `Core Enums & Types`, `Audit Plugins Base`, `Module: technical_seo.py`, `Orchestrator Execution Context`, `Module: tech_stack.py`, `Module: Raw proof for a single Issue. Keep this concrete and inspectable —     a reviewe`?**
  _High betweenness centrality (0.056) - this node is a cross-community bridge._
- **Are the 15 inferred relationships involving `Evidence` (e.g. with `.run()` and `Severity`) actually correct?**
  _`Evidence` has 15 INFERRED edges - model-reasoned connections that need verification._
- **Are the 43 inferred relationships involving `Project` (e.g. with `_get_owned_website()` and `get_issue()`) actually correct?**
  _`Project` has 43 INFERRED edges - model-reasoned connections that need verification._
- **Are the 43 inferred relationships involving `Website` (e.g. with `_get_owned_website()` and `get_issue()`) actually correct?**
  _`Website` has 43 INFERRED edges - model-reasoned connections that need verification._
- **Are the 39 inferred relationships involving `Severity` (e.g. with `AccessibilityPlugin` and `AuditPlugin`) actually correct?**
  _`Severity` has 39 INFERRED edges - model-reasoned connections that need verification._