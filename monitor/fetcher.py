"""Resilient HTTP fetcher tuned for Brazilian government portals (.gov.br / SERPRO)."""

from __future__ import annotations

import re
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import Optional
from urllib.parse import quote_plus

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
    timeout: float = 12.0,
    retries: int = 1,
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


_LAST_RSS_FETCH_TS: float = 0.0


def fetch_google_news_rss(
    query: str,
    lookback_days: int = 14,
    hl: str = "pt-BR",
    gl: str = "BR",
    ceid: str = "BR:pt-419",
    max_items: int = 15,
    timeout: float = 20.0,
) -> list[dict[str, str]]:
    """Fetch recent regulatory news/gazette items via free public Google News RSS with 429 pacing."""
    global _LAST_RSS_FETCH_TS
    q = query.strip()
    if not q:
        return []
    if "when:" not in q:
        q = f"{q} when:{lookback_days}d"

    rss_url = (
        f"https://news.google.com/rss/search"
        f"?q={quote_plus(q)}&hl={hl}&gl={gl}&ceid={ceid}"
    )

    # Polite pacing between consecutive Google News RSS requests to prevent HTTP 429 throttling
    elapsed = time.monotonic() - _LAST_RSS_FETCH_TS
    if _LAST_RSS_FETCH_TS > 0 and elapsed < 2.5:
        time.sleep(2.5 - elapsed)

    backoff = (5.0, 12.0)
    resp = None
    for attempt in range(len(backoff) + 1):
        with httpx.Client(headers=DEFAULT_HEADERS, follow_redirects=True, timeout=timeout) as client:
            resp = client.get(rss_url)
            _LAST_RSS_FETCH_TS = time.monotonic()
            if resp.status_code == 429 and attempt < len(backoff):
                time.sleep(backoff[attempt])
                continue
            resp.raise_for_status()
            break
    root = ET.fromstring(resp.text)

    items: list[dict[str, str]] = []
    for node in root.findall("./channel/item")[:max_items]:
        title = (node.findtext("title") or "").strip()
        link = (node.findtext("link") or "").strip()
        pub_date = (node.findtext("pubDate") or "").strip()
        source_el = node.find("source")
        source_name = (source_el.text or "").strip() if source_el is not None and source_el.text else ""
        raw_desc = (node.findtext("description") or "").strip()
        snippet = re.sub(r"<[^>]+>", " ", raw_desc)
        snippet = re.sub(r"\s+", " ", snippet).strip()[:400]
        if title and link:
            items.append(
                {
                    "title": title,
                    "url": link,
                    "published_date": pub_date,
                    "publisher": source_name,
                    "snippet": snippet,
                }
            )
    return items


def fetch_pdf_text(
    url: str,
    max_pages: int = 5,
    max_chars: int = 4500,
    timeout: float = 15.0,
) -> Optional[str]:
    """Download a regulatory PDF and extract clean text from its first few pages."""
    if not url or ".pdf" not in url.lower():
        return None

    import io
    from pypdf import PdfReader

    pdf_bytes: Optional[bytes] = None
    for verify in (True, False):
        try:
            with httpx.Client(
                headers=DEFAULT_HEADERS,
                follow_redirects=True,
                timeout=timeout,
                verify=verify,
            ) as client:
                resp = client.get(url)
                if resp.status_code >= 400:
                    return None
                content_type = (resp.headers.get("content-type") or "").lower()
                if "pdf" not in content_type and not resp.content.startswith(b"%PDF"):
                    return None
                # Guard against huge multi-hundred-MB attachments (>15MB)
                if len(resp.content) > 15 * 1024 * 1024:
                    return None
                pdf_bytes = resp.content
                break
        except httpx.ConnectError as exc:
            if verify and ("CERTIFICATE_VERIFY_FAILED" in str(exc) or "SSL" in str(exc).upper()):
                continue
            return None
        except Exception:
            return None

    if not pdf_bytes:
        return None

    try:
        reader = PdfReader(io.BytesIO(pdf_bytes))
        chunks: list[str] = []
        total_len = 0
        for page in reader.pages[:max_pages]:
            page_text = re.sub(r"\s+", " ", page.extract_text() or "").strip()
            if page_text:
                chunks.append(page_text)
                total_len += len(page_text)
                if total_len >= max_chars:
                    break
        extracted = "\n".join(chunks).strip()
        return extracted[:max_chars] if extracted else None
    except Exception:
        return None
