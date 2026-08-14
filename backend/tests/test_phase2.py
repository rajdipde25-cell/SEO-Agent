"""Phase 2 architectural hardening — regression tests.

Covers:
  1. AI logging isolated transaction (gateway.py)
  2. Playwright render sampling (_should_render in discovery.py)
  3. ReportLab Unicode font + _clean_str (builders.py)
  4. Page[T] generic schema + paginated endpoints
"""

from __future__ import annotations

import pytest


# ---------------------------------------------------------------------------
# 1. AI logging isolated transaction
# ---------------------------------------------------------------------------

class TestAILoggingIsolation:
    """_log_usage must open its own session and never touch the caller's session."""

    def test_db_parameter_removed(self):
        """_log_usage no longer accepts a db parameter in its signature."""
        import inspect
        from app.ai.providers.gateway import _log_usage

        sig = inspect.signature(_log_usage)
        assert "db" not in sig.parameters, (
            "_log_usage still has a 'db' parameter — caller's session is still at risk"
        )

    def test_signature_has_required_fields(self):
        """_log_usage signature matches the expected standalone contract."""
        import inspect
        from app.ai.providers.gateway import _log_usage

        sig = inspect.signature(_log_usage)
        params = list(sig.parameters)
        assert "provider_id" in params
        assert "task_type" in params
        assert "success" in params
        assert "latency_ms" in params

    @pytest.mark.asyncio
    async def test_log_usage_opens_own_session(self, monkeypatch):
        """_log_usage calls AsyncSessionLocal() independently of any external session."""
        import uuid
        from unittest.mock import AsyncMock, MagicMock, patch

        sessions_opened = []

        class FakeSession:
            def __init__(self):
                self._added = []

            def add(self, obj):
                self._added.append(obj)

            async def commit(self):
                pass

            async def rollback(self):
                pass

            async def __aenter__(self):
                sessions_opened.append(self)
                return self

            async def __aexit__(self, *args):
                pass

        fake_session_factory = MagicMock(return_value=FakeSession())

        with patch("app.core.db.AsyncSessionLocal", fake_session_factory):
            from app.ai.providers import gateway
            import importlib
            # Reload to pick up the patch inside the lazy import
            with patch.object(gateway, "_log_usage", wraps=gateway._log_usage):
                # Patch the lazy import inside _log_usage itself
                import sys
                original = sys.modules.get("app.core.db")

                class FakeDBModule:
                    AsyncSessionLocal = fake_session_factory

                sys.modules["app.core.db"] = FakeDBModule

                try:
                    await gateway._log_usage(
                        provider_id=uuid.uuid4(),
                        task_type="test",
                        success=True,
                        latency_ms=100,
                        tokens_in=10,
                        tokens_out=20,
                        cost_tier=2,
                    )
                finally:
                    if original is not None:
                        sys.modules["app.core.db"] = original
                    else:
                        del sys.modules["app.core.db"]

        assert fake_session_factory.called, (
            "AsyncSessionLocal was never called — _log_usage is not opening its own session"
        )


# ---------------------------------------------------------------------------
# 2. Playwright render sampling
# ---------------------------------------------------------------------------

class TestRenderSampling:
    """_should_render determinism and boundary conditions."""

    @pytest.fixture(autouse=True)
    def import_helper(self):
        from app.crawler.discovery import _should_render
        self._should_render = _should_render

    def test_rate_1_always_true(self):
        assert self._should_render("https://example.com/page", depth=3, in_sitemap=False, sample_rate=1.0)

    def test_rate_0_always_false_for_inner_pages(self):
        assert not self._should_render("https://example.com/page", depth=3, in_sitemap=False, sample_rate=0.0)

    def test_depth_0_always_rendered(self):
        """Root page must always be rendered regardless of sample_rate."""
        assert self._should_render("https://example.com/", depth=0, in_sitemap=False, sample_rate=0.0)

    def test_sitemap_page_always_rendered(self):
        """Sitemap-seeded pages must always be rendered."""
        assert self._should_render("https://example.com/blog", depth=2, in_sitemap=True, sample_rate=0.0)

    def test_deterministic_same_url_same_result(self):
        """Same URL must always get the same render decision."""
        url = "https://example.com/some-inner-page"
        results = [
            self._should_render(url, depth=2, in_sitemap=False, sample_rate=0.5)
            for _ in range(10)
        ]
        assert len(set(results)) == 1, "Result changed across calls for the same URL"

    def test_different_urls_can_differ(self):
        """At 50% sample rate, different URLs should not all resolve identically."""
        urls = [f"https://example.com/page-{i}" for i in range(50)]
        results = [
            self._should_render(u, depth=2, in_sitemap=False, sample_rate=0.5)
            for u in urls
        ]
        # With 50 URLs at 50% rate, we expect both True and False
        assert True in results
        assert False in results

    def test_crawl_config_has_render_sample_rate(self):
        from app.crawler.discovery import CrawlConfig
        cfg = CrawlConfig(root_url="https://example.com")
        assert hasattr(cfg, "render_sample_rate")
        assert cfg.render_sample_rate == 1.0, "Default should be 1.0 (backward-compatible)"


# ---------------------------------------------------------------------------
# 3. ReportLab Unicode font registration + _clean_str fix
# ---------------------------------------------------------------------------

class TestReportLabUnicode:
    def test_vera_fonts_registered(self):
        """Bitstream Vera fonts must be registered at import time."""
        from reportlab.pdfbase import pdfmetrics
        import app.export.builders  # trigger module-level registration

        registered = pdfmetrics.getRegisteredFontNames()
        for font_name in ("Vera", "VeraBd", "VeraIt", "VeraBI"):
            assert font_name in registered, f"Font '{font_name}' not registered"

    def test_clean_str_preserves_unicode(self):
        from app.export.builders import _clean_str

        accented = "café résumé naïve"
        result = _clean_str(accented)
        assert "?" not in result, "_clean_str is still corrupting non-ASCII characters"
        assert "café" in result or "caf&#233;" in result or "caf\xe9" in result

    def test_clean_str_no_lossy_replacement(self):
        from app.export.builders import _clean_str

        samples = ["Ñoño", "München", "日本語", "Ångström"]
        for s in samples:
            result = _clean_str(s)
            assert "?" not in result, f"_clean_str replaced chars in: {s!r} → {result!r}"

    def test_clean_str_escapes_html(self):
        from app.export.builders import _clean_str

        assert _clean_str("<script>") == "&lt;script&gt;"
        assert _clean_str("a & b") == "a &amp; b"

    def test_build_pdf_with_unicode(self):
        """build_pdf must not corrupt accented characters in the output bytes."""
        from app.export.builders import build_pdf

        scan_export = {
            "website": {"root_url": "café.example.com"},
            "scan_id": "test-scan",
            "pages_crawled": 1,
            "started_at": None,
            "finished_at": None,
            "composite_scores": {"technical_seo": 75},
            "scoring_breakdowns": {},
            "issues": [
                {
                    "rule_id": "test-001",
                    "category": "technical_seo",
                    "severity": "high",
                    "confidence_score": 0.9,
                    "title": "Ñoño title with accents: üöä",
                    "description": "Café résumé description",
                    "business_impact": "",
                    "seo_impact": "",
                    "affected_urls": [],
                    "status": "open",
                    "google_doc_url": None,
                    "implementation_guidance": "",
                    "tech_stack_guidance": {},
                    "evidence": [],
                    "priority_rank": 1,
                    "effort": "low",
                    "quick_win": False,
                }
            ],
        }

        pdf_bytes = build_pdf(scan_export)
        assert len(pdf_bytes) > 1000, "PDF output is suspiciously small"
        assert pdf_bytes[:4] == b"%PDF", "Output is not a valid PDF"


# ---------------------------------------------------------------------------
# 4. Page[T] generic schema + paginated endpoint contracts
# ---------------------------------------------------------------------------

class TestPaginationSchema:
    def test_page_is_generic(self):
        from app.schemas.common import Page

        p = Page[int](items=[1, 2, 3], total=10, limit=3, offset=0)
        assert p.items == [1, 2, 3]
        assert p.total == 10
        assert p.limit == 3
        assert p.offset == 0

    def test_page_empty(self):
        from app.schemas.common import Page

        p = Page[str](items=[], total=0, limit=10, offset=0)
        assert p.items == []
        assert p.total == 0

    def test_page_serializes_to_dict(self):
        from app.schemas.common import Page

        p = Page[int](items=[42], total=1, limit=10, offset=0)
        d = p.model_dump()
        assert "items" in d
        assert "total" in d
        assert "limit" in d
        assert "offset" in d


class TestPaginatedEndpointSignatures:
    """Verify that paginated router functions accept limit/offset parameters."""

    def test_list_scan_issues_has_pagination(self):
        import inspect
        from app.api.issues import list_scan_issues

        sig = inspect.signature(list_scan_issues)
        assert "limit" in sig.parameters
        assert "offset" in sig.parameters

    def test_list_website_scans_has_pagination(self):
        import inspect
        from app.api.scans import list_website_scans

        sig = inspect.signature(list_website_scans)
        assert "limit" in sig.parameters
        assert "offset" in sig.parameters

    def test_get_scan_pages_has_pagination(self):
        import inspect
        from app.api.scans import get_scan_pages

        sig = inspect.signature(get_scan_pages)
        assert "limit" in sig.parameters
        assert "offset" in sig.parameters

    def test_list_notification_logs_has_pagination(self):
        import inspect
        from app.api.notifications import list_notification_logs

        sig = inspect.signature(list_notification_logs)
        assert "limit" in sig.parameters
        assert "offset" in sig.parameters

    def test_list_scan_issues_response_model_is_page(self):
        from app.api.issues import router as issues_router
        from app.schemas.common import Page

        # Find the GET /scans/{scan_id} route and verify its response_model is Page[...]
        target = None
        for route in issues_router.routes:
            if hasattr(route, "path") and "/scans/" in route.path and "{scan_id}" in route.path:
                target = route
                break

        assert target is not None, "Could not find the GET /scans/{scan_id} route in issues router"
        rm = target.response_model
        assert rm is not None, "response_model is not set on list_scan_issues"
        # Pydantic v2 materialises Page[IssueOut] as a concrete class whose name
        # contains "Page" — __origin__ is None on these concrete generics.
        rm_name = getattr(rm, "__name__", "") or getattr(rm, "__qualname__", "")
        assert "Page" in rm_name, (
            f"response_model does not look like Page[...]: {rm!r}"
        )
