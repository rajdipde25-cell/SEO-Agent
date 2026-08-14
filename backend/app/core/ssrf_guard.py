"""SSRF guard for outbound requests to attacker-influenceable URLs
(crawl targets, AI provider `base_url`s).

Registered as an httpx `request` event hook so it runs on *every* request a
client sends, including each hop of a redirect chain (manual loops in
fetcher.py, or httpx's own follow_redirects=True) — checking only the
initial URL is not enough, since a public URL can redirect to an internal
one.

ponytail: hostname resolution happens just before the request, and httpx
resolves DNS again independently when it actually connects — a narrow
DNS-rebinding TOCTOU window remains between the two lookups. Closing it
needs a custom transport that connects directly to the IP this hook
validated; add one if a threat model requires defending against an
attacker who controls DNS TTL/timing, not just the request URL/redirects.
"""

from __future__ import annotations

import asyncio
import ipaddress
import socket

import httpx

ALLOWED_SCHEMES = {"http", "https"}


class BlockedURLError(httpx.RequestError):
    """Raised when a request targets a disallowed (private/internal) address."""


def _is_disallowed_ip(ip_str: str) -> bool:
    ip = ipaddress.ip_address(ip_str)
    return (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


async def _resolve_host_ips(host: str) -> list[str]:
    loop = asyncio.get_running_loop()
    try:
        infos = await loop.getaddrinfo(host, None)
    except socket.gaierror:
        return []
    return list({info[4][0] for info in infos})


async def block_private_network_requests(request: httpx.Request) -> None:
    """httpx `request` event hook: raise `BlockedURLError` (a
    `httpx.RequestError` subclass, so it's caught by existing
    `except httpx.HTTPError` handlers) if `request.url` doesn't resolve to a
    public address.
    """
    url = request.url
    if url.scheme not in ALLOWED_SCHEMES:
        raise BlockedURLError(f"Blocked scheme: {url.scheme!r}", request=request)

    host = url.host
    if not host:
        raise BlockedURLError("Blocked request with no host", request=request)

    ips = await _resolve_host_ips(host)
    if not ips:
        raise BlockedURLError(f"Could not resolve host: {host!r}", request=request)

    for ip_str in ips:
        if _is_disallowed_ip(ip_str):
            raise BlockedURLError(
                f"Blocked request to non-public address {ip_str} (host {host!r})",
                request=request,
            )


SAFE_EVENT_HOOKS: dict[str, list] = {"request": [block_private_network_requests]}
