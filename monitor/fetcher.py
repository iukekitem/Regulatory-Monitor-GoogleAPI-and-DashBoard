"""Resilient HTTP fetcher tuned for Brazilian government portals (.gov.br / SERPRO)."""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Optional

import httpx


DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7",
    "Cache-Control": "no-cache",
}


@dataclass
class FetchResult:
    url: str
    final_url: str
    status_code: Optional[int]
    html: str
    ok: bool
    ssl_fallback_used: bool = False
    error: Optional[str] = None


def fetch_page(
    url: str,
    timeout: float = 25.0,
    retries: int = 2,
) -> FetchResult:
    """Fetch a webpage with retries and graceful SSL fallback for legacy .gov.br chains."""
    last_error: Optional[str] = None
    ssl_fallback_used = False

    for attempt in range(retries + 1):
        verify = not ssl_fallback_used
        try:
            with httpx.Client(
                headers=DEFAULT_HEADERS,
                follow_redirects=True,
                timeout=timeout,
                verify=verify,
            ) as client:
                resp = client.get(url)
                if resp.status_code >= 400:
                    last_error = f"HTTP {resp.status_code}"
                    if attempt < retries and resp.status_code in (429, 500, 502, 503, 504):
                        time.sleep(1.5 * (attempt + 1))
                        continue
                    return FetchResult(
                        url=url,
                        final_url=str(resp.url),
                        status_code=resp.status_code,
                        html="",
                        ok=False,
                        ssl_fallback_used=ssl_fallback_used,
                        error=last_error,
                    )

                # Ensure proper UTF-8 / Brazilian Portuguese decoding
                resp.encoding = resp.encoding or "utf-8"
                return FetchResult(
                    url=url,
                    final_url=str(resp.url),
                    status_code=resp.status_code,
                    html=resp.text,
                    ok=True,
                    ssl_fallback_used=ssl_fallback_used,
                )
        except httpx.ConnectError as exc:
            msg = str(exc)
            # Many Brazilian state .gov.br sites omit intermediate ICP-Brasil certs
            if ("CERTIFICATE_VERIFY_FAILED" in msg or "SSL" in msg.upper()) and not ssl_fallback_used:
                ssl_fallback_used = True
                last_error = f"SSL fallback triggered: {msg}"
                continue
            last_error = f"Connection error: {msg}"
        except httpx.TimeoutException:
            last_error = f"Timed out after {timeout}s"
        except httpx.HTTPError as exc:
            last_error = f"HTTP error: {exc}"

        if attempt < retries:
            time.sleep(1.5 * (attempt + 1))

    return FetchResult(
        url=url,
        final_url=url,
        status_code=None,
        html="",
        ok=False,
        ssl_fallback_used=ssl_fallback_used,
        error=last_error or "Unknown fetch error",
    )
