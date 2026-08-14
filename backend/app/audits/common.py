"""Small shared helpers for audit plugins. Contains NO plugins itself (safe for
PluginRegistry.discover() to import — it registers nothing).
"""

from __future__ import annotations

from typing import Any, Iterable

from app.crawler.types import PageRecord

URL_CAP = 200


def dedup_cap(urls: Iterable[str], cap: int = URL_CAP) -> tuple[list[str], bool]:
    """De-duplicate preserving order and cap the list. Returns (urls, truncated)."""
    seen: set[str] = set()
    out: list[str] = []
    for u in urls:
        if not u or u in seen:
            continue
        seen.add(u)
        out.append(u)
    if len(out) > cap:
        return out[:cap], True
    return out, False


def page_url(page: PageRecord) -> str:
    return page.get("final_url") or page.get("url", "")


def is_html_page(page: PageRecord) -> bool:
    """True for real HTML documents worth auditing (2xx, has body/text)."""
    status = page.get("status_code")
    if status is not None and not (200 <= status < 300):
        return False
    ctype = ""
    headers = page.get("headers") or {}
    for k, v in headers.items():
        if k.lower() == "content-type":
            ctype = (v or "").lower()
            break
    if ctype and "html" not in ctype:
        return False
    return bool(page.get("html_raw") or page.get("text_content") or page.get("title"))


def header_get(headers: dict[str, Any] | None, name: str) -> str | None:
    if not headers:
        return None
    target = name.lower()
    for k, v in headers.items():
        if k.lower() == target:
            return v
    return None
