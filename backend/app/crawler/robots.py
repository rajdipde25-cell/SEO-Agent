"""robots.txt fetching and parsing.

Exposes a small, dependency-light wrapper around `robotexclusionrulesparser`
so the rest of the crawler never has to think about robots.txt syntax.
Network failures / malformed robots.txt must never raise — an unreachable or
missing robots.txt is treated as "allow everything", which matches standard
crawler behavior (absence of robots.txt is not a disallow signal).
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from urllib.parse import urljoin, urlparse

import httpx
from robotexclusionrulesparser import RobotExclusionRulesParser

from app.core.ssrf_guard import SAFE_EVENT_HOOKS

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT_SECONDS = 10.0


@dataclass
class RobotsPolicy:
    """Parsed robots.txt for a single origin.

    `fetched` is False when the fetch failed or returned a non-200/404
    status in a way we couldn't interpret — callers should treat that as
    "allow everything" (see `is_allowed`), which the parser already does
    when it has no rules loaded.
    """

    origin: str
    raw_text: str = ""
    fetched: bool = False
    status_code: int | None = None
    _parser: RobotExclusionRulesParser = field(default_factory=RobotExclusionRulesParser)

    def is_allowed(self, url: str, user_agent: str) -> bool:
        """Return True if `user_agent` is allowed to fetch `url`.

        Delegates to robotexclusionrulesparser. If no robots.txt was ever
        successfully loaded, the parser has no rules and allows everything.
        """
        try:
            return bool(self._parser.is_allowed(user_agent, url))
        except Exception:  # pragma: no cover - defensive, parser is 3rd party
            logger.warning("robots.txt evaluation failed for %s; defaulting to allow", url)
            return True

    def get_sitemap_urls(self) -> list[str]:
        return get_sitemap_urls(self.raw_text)


async def fetch_robots_policy(
    origin: str,
    *,
    user_agent: str,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
    client: httpx.AsyncClient | None = None,
) -> RobotsPolicy:
    """Fetch and parse robots.txt for `origin` (scheme + netloc).

    Never raises: network errors, timeouts, and non-200 responses all result
    in a `RobotsPolicy` with `fetched=False` and an "allow all" parser.
    """
    robots_url = urljoin(origin.rstrip("/") + "/", "robots.txt")
    policy = RobotsPolicy(origin=origin)

    owns_client = client is None
    http_client = client or httpx.AsyncClient(
        timeout=timeout,
        headers={"User-Agent": user_agent},
        follow_redirects=True,
        event_hooks=SAFE_EVENT_HOOKS,
    )
    try:
        response = await http_client.get(robots_url)
        policy.status_code = response.status_code
        if response.status_code == 200:
            policy.raw_text = response.text
            policy._parser.parse(policy.raw_text)
            policy.fetched = True
        else:
            logger.info(
                "robots.txt at %s returned status %s; treating as allow-all",
                robots_url,
                response.status_code,
            )
    except httpx.HTTPError as exc:
        logger.info("Could not fetch robots.txt at %s: %s; treating as allow-all", robots_url, exc)
    except Exception as exc:  # pragma: no cover - defensive
        logger.warning("Unexpected error fetching robots.txt at %s: %s", robots_url, exc)
    finally:
        if owns_client:
            await http_client.aclose()

    return policy


def is_allowed(url: str, user_agent: str, robots_txt: str) -> bool:
    """Stateless convenience: parse `robots_txt` inline and check `url`.

    Prefer `RobotsPolicy.is_allowed` when doing multiple checks against the
    same robots.txt (avoids re-parsing). This function exists for callers
    that only have the raw text on hand.
    """
    parser = RobotExclusionRulesParser()
    try:
        if robots_txt:
            parser.parse(robots_txt)
        return bool(parser.is_allowed(user_agent, url))
    except Exception:  # pragma: no cover - defensive, 3rd party parser
        logger.warning("robots.txt parsing failed; defaulting to allow for %s", url)
        return True


def get_sitemap_urls(robots_txt: str) -> list[str]:
    """Extract `Sitemap:` directive values from raw robots.txt content.

    Tolerates malformed/missing content — always returns a list (possibly
    empty), never raises.
    """
    if not robots_txt:
        return []

    sitemap_urls: list[str] = []
    try:
        for line in robots_txt.splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            if ":" not in stripped:
                continue
            key, _, value = stripped.partition(":")
            if key.strip().lower() == "sitemap":
                candidate = value.strip()
                if candidate and _looks_like_url(candidate):
                    sitemap_urls.append(candidate)
    except Exception as exc:  # pragma: no cover - defensive
        logger.warning("Failed to extract sitemap URLs from robots.txt: %s", exc)
        return []

    return sitemap_urls


def _looks_like_url(value: str) -> bool:
    try:
        parsed = urlparse(value)
        return bool(parsed.scheme and parsed.netloc)
    except ValueError:
        return False
