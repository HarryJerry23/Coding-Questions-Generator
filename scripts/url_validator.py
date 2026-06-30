"""Live validation of resource URLs embedded in question-text markdown.

The question-text generator emits `<a href="...">` documentation links that the LLM guesses,
so dead links can ship. This module HTTP-checks each link and drops the confirmed-dead ones
(unwrapping the anchor to its plain text so the resource name survives). Uses only the stdlib
`urllib` — no extra dependency. If every link fails with a network error (i.e. we're offline),
nothing is stripped, so an offline run never nukes all links.
"""

import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Optional

# Matches a full anchor tag so we can unwrap dead ones: group 1 = href, group 2 = inner text.
_ANCHOR_RE = re.compile(
    r'<a\b[^>]*?href=["\'](https?://[^"\']+)["\'][^>]*>(.*?)</a>',
    re.IGNORECASE | re.DOTALL,
)
_HREF_RE = re.compile(r'href=["\'](https?://[^"\']+)["\']', re.IGNORECASE)
_USER_AGENT = "Mozilla/5.0 (compatible; cqg-link-validator/1.0)"


@dataclass
class UrlCheck:
    url: str
    alive: bool
    status: Optional[int]
    reason: str  # "ok" | "HTTP <code>" | "network: ..." | "unreachable"

    @property
    def network_error(self) -> bool:
        return self.reason.startswith("network") or self.reason == "unreachable"


def extract_urls(markdown: str) -> list[str]:
    """Return de-duplicated href URLs (in first-seen order)."""
    return list(dict.fromkeys(_HREF_RE.findall(markdown or "")))


def check_url(url: str, timeout: float = 5.0) -> UrlCheck:
    """HEAD then GET (some hosts reject HEAD with 405). 2xx/3xx => alive."""
    for method in ("HEAD", "GET"):
        try:
            req = urllib.request.Request(
                url, method=method, headers={"User-Agent": _USER_AGENT}
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                code = resp.getcode()
                if 200 <= code < 400:
                    return UrlCheck(url, True, code, "ok")
                if method == "GET":
                    return UrlCheck(url, False, code, f"HTTP {code}")
        except urllib.error.HTTPError as e:
            if method == "GET":
                return UrlCheck(url, False, e.code, f"HTTP {e.code}")
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            if method == "GET":
                return UrlCheck(url, False, None, f"network: {e}")
    return UrlCheck(url, False, None, "unreachable")


def validate_and_clean(markdown: str, timeout: float = 5.0) -> tuple[str, list[UrlCheck]]:
    """Check every href; unwrap confirmed-dead anchors to plain text.

    Returns (cleaned_markdown, checks). If all links fail with network errors (offline),
    the markdown is returned unchanged.
    """
    urls = extract_urls(markdown)
    if not urls:
        return markdown, []

    checks = [check_url(u, timeout=timeout) for u in urls]

    # Offline guard: if nothing was reachable, don't strip anything.
    if checks and all(c.network_error for c in checks):
        return markdown, checks

    dead = {c.url for c in checks if not c.alive and not c.network_error}
    if not dead:
        return markdown, checks

    def _unwrap(match: "re.Match") -> str:
        href, inner = match.group(1), match.group(2)
        return inner if href in dead else match.group(0)

    cleaned = _ANCHOR_RE.sub(_unwrap, markdown)
    return cleaned, checks
