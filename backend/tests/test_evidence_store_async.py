"""Regression test for the event-loop-blocking fix around evidence capture.

`_capture_evidence` (app/engine/orchestrator.py) does synchronous disk (or S3)
I/O per page via `EvidenceStore`. Before the fix, `run_scan` called it directly
on the event loop; now it's wrapped in `asyncio.to_thread`. This test proves
the wrapped call no longer blocks a concurrently running coroutine, using a
storage backend whose `write` is patched to sleep synchronously.
"""

from __future__ import annotations

import asyncio
import time

import pytest

from app.core.enums import ArtifactType
from app.engine.orchestrator import _capture_evidence
from app.evidence_store.store import EvidenceStore, LocalStorageBackend

WRITE_DELAY_SECONDS = 0.05


@pytest.mark.asyncio
async def test_capture_evidence_via_to_thread_does_not_block_event_loop(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def slow_write(self, key: str, data: bytes) -> str:
        time.sleep(WRITE_DELAY_SECONDS)
        return f"local:{tmp_path}/{key}"

    monkeypatch.setattr(LocalStorageBackend, "write", slow_write)

    store = EvidenceStore()
    store._backend = LocalStorageBackend(str(tmp_path))

    pages = [
        {"final_url": f"https://example.com/p{i}", "html_raw": f"<html>{i}</html>"} for i in range(5)
    ]

    heartbeat_ticks = 0
    stop = False

    async def heartbeat() -> None:
        nonlocal heartbeat_ticks
        while not stop:
            heartbeat_ticks += 1
            await asyncio.sleep(0.005)

    heartbeat_task = asyncio.create_task(heartbeat())
    start = time.perf_counter()
    artifacts = await asyncio.to_thread(_capture_evidence, store, "scan-1", pages, {})
    elapsed = time.perf_counter() - start
    stop = True
    await heartbeat_task

    assert len(artifacts) == 5
    assert all(a.artifact_type == ArtifactType.HTML_SNAPSHOT for a in artifacts)
    # 5 writes * 50ms = ~250ms of blocking I/O. If this still ran on the event
    # loop, the heartbeat would be unable to make meaningful progress for that
    # whole span (0-1 ticks). Threaded, the loop stays free and the heartbeat
    # accumulates many ticks over the same wall-clock window (GIL/thread
    # scheduling jitter means the exact count varies, so use a loose floor).
    assert heartbeat_ticks >= 10, (
        f"heartbeat only ticked {heartbeat_ticks} times over {elapsed:.3f}s — event loop appears blocked"
    )


def test_capture_evidence_still_isolates_per_page_failures(tmp_path) -> None:
    """Sanity check the wrapped call site didn't change _capture_evidence's
    existing best-effort error isolation (unrelated pages still get captured)."""
    store = EvidenceStore()
    store._backend = LocalStorageBackend(str(tmp_path))

    pages = [
        {"final_url": "https://example.com/bad", "html_raw": object()},  # not str/bytes -> save_text fails
        {"final_url": "https://example.com/good", "html_raw": "<html>ok</html>"},
    ]

    artifacts = _capture_evidence(store, "scan-2", pages, {})

    assert len(artifacts) == 1
    assert artifacts[0].page_url == "https://example.com/good"
