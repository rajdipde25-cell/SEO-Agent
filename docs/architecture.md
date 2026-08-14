# System Architecture Design

This document details the architecture of the Website Intelligence Platform (WIP), highlighting the interaction between the multi-agent task execution model, the backend REST services, and the data schema.

---

## 🏗️ High-Level Topology

```mermaid
graph TD
  User([User / Browser]) -->|HTTPS| React[React / Vite SPA]
  React -->|REST / JSON| FastAPI[FastAPI REST API Gateway]
  FastAPI -->|Async DB Connections| SQLite[(SQLite wip.db)]
  FastAPI -->|Celery beat / broker| Redis[(Redis Broker)]
  Redis -->|Task queue| Celery[Celery Task Worker]
  Celery -->|Audit Jobs| AuditEngine[Audit Execution Engine]
  AuditEngine -->|Model requests| RoutingEngine[Intelligent AI Router]
  RoutingEngine -->|REST call| Providers[AI API Endpoints: OpenAI, Anthropic, Custom, MCP]
```

---

## 🔑 Key Pillars

### 1. Intelligent AI Routing
Rather than matching tasks to a single hard-coded provider, the gateway uses **capability-based auto-routing**.
*   **Provider Registration:** Each provider advertises its formats (`openai`, `anthropic`, `mcp`, `custom`) and capability descriptors (`reasoning`, `coding`, `tool_use`, `streaming`, `long_context`, `multimodal`).
*   **Capability Matching:** When a task requests a certain capability (e.g. `coding` with a context size of `128k`), the routing engine filters and assigns the lowest cost tier matching that criteria.
*   **Failover & Circuit-Breaking:** Transparently falls back to secondary options if latency spikes, health checks fail, or rate limits are hit.

### 2. Scoped Multi-Tenancy Organization
The data layer enforces multi-tenancy at the **Organization** level.
*   Every `User` is linked to an `Organization` via an `OrgMembership` role (`OWNER`, `ADMIN`, `MEMBER`).
*   Database calls verify that requested resources (`Project`, `Website`, `Scan`, `Issue`, `NotificationRule`) belong to the user's organization scope.

### 3. PostgreSQL & SQLite Compatibility
The schema compiles on both PostgreSQL (for production scales) and SQLite (for zero-friction local development and automated pytest runs). PostgreSQL native `JSONB` and `ARRAY` types are dynamically mapped to `JSON` columns when executing on the SQLite dialect.

---

## 💾 Core Models

```mermaid
erDiagram
  ORGANIZATION ||--o{ ORGMEMBERSHIP : has
  USER ||--o{ ORGMEMBERSHIP : joins
  ORGANIZATION ||--o{ PROJECT : contains
  PROJECT ||--o{ WEBSITE : contains
  WEBSITE ||--o{ COMPETITORSITE : monitors
  WEBSITE ||--o{ SCAN : triggers
  WEBSITE ||--o{ NOTIFICATIONRULE : alerts
  SCAN ||--o{ PAGE : crawls
  SCAN ||--o{ ISSUE : findings
  SCAN ||--o{ CATEGORYSCORE : reports
  NOTIFICATIONRULE ||--o{ NOTIFICATIONLOG : records
```
