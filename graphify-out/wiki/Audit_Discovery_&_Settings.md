# Audit Discovery & Settings

> 64 nodes · cohesion 0.06

## Key Concepts

- **ArtifactType** (17 connections) — `backend/app/core/enums.py`
- **run_scan()** (16 connections) — `backend/app/engine/orchestrator.py`
- **EvidenceStore** (15 connections) — `backend/app/evidence_store/store.py`
- **Settings** (14 connections) — `backend/app/core/config.py`
- **ScanResult** (12 connections) — `backend/app/engine/orchestrator.py`
- **LocalStorageBackend** (10 connections) — `backend/app/evidence_store/store.py`
- **S3StorageBackend** (10 connections) — `backend/app/evidence_store/store.py`
- **StoredArtifact** (9 connections) — `backend/app/evidence_store/store.py`
- **orchestrator.py** (8 connections) — `backend/app/engine/orchestrator.py`
- **_capture_evidence()** (8 connections) — `backend/app/engine/orchestrator.py`
- **StorageBackend** (8 connections) — `backend/app/evidence_store/store.py`
- **build_graph()** (7 connections) — `backend/app/engine/graph_builder.py`
- **store.py** (7 connections) — `backend/app/evidence_store/store.py`
- **.save_bytes()** (7 connections) — `backend/app/evidence_store/store.py`
- **get_settings()** (6 connections) — `backend/app/core/config.py`
- **_run_crawl()** (6 connections) — `backend/app/engine/orchestrator.py`
- **_build_backend()** (6 connections) — `backend/app/evidence_store/store.py`
- **_run_plugins()** (5 connections) — `backend/app/engine/orchestrator.py`
- **test_capture_evidence_still_isolates_per_page_failures()** (5 connections) — `backend/tests/test_evidence_store_async.py`
- **test_capture_evidence_via_to_thread_does_not_block_event_loop()** (5 connections) — `backend/tests/test_evidence_store_async.py`
- **graph_builder.py** (4 connections) — `backend/app/engine/graph_builder.py`
- **GraphSummary** (4 connections) — `backend/app/engine/graph_builder.py`
- **_norm()** (4 connections) — `backend/app/engine/graph_builder.py`
- **_to_scored()** (4 connections) — `backend/app/engine/orchestrator.py`
- **.__init__()** (4 connections) — `backend/app/evidence_store/store.py`
- *... and 39 more nodes in this community*

## Relationships

- [Module: types.py](Module-_types.py.md) (6 shared connections)
- [POEM Entry Builder](POEM_Entry_Builder.md) (5 shared connections)
- [Database Schemas](Database_Schemas.md) (5 shared connections)
- [Module: base.py](Module-_base.py.md) (4 shared connections)
- [Module: alerts.py](Module-_alerts.py.md) (4 shared connections)
- [AI Gateway Orchestrator](AI_Gateway_Orchestrator.md) (3 shared connections)
- [Audit Plugins Base](Audit_Plugins_Base.md) (2 shared connections)
- [Core Enums & Types](Core_Enums_%26_Types.md) (2 shared connections)
- [Orchestrator Execution Context](Orchestrator_Execution_Context.md) (2 shared connections)
- [Module: discovery.py](Module-_discovery.py.md) (1 shared connections)
- [Module: tech_stack.py](Module-_tech_stack.py.md) (1 shared connections)
- [Module: scoring.py](Module-_scoring.py.md) (1 shared connections)

## Source Files

- `backend/app/audits/base.py`
- `backend/app/core/config.py`
- `backend/app/core/enums.py`
- `backend/app/engine/graph_builder.py`
- `backend/app/engine/orchestrator.py`
- `backend/app/evidence_store/store.py`
- `backend/tests/test_evidence_store_async.py`

## Audit Trail

- EXTRACTED: 193 (73%)
- INFERRED: 73 (27%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*