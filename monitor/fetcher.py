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


def fetch_jornal_mg_publications(
    search_text: str = "Loteria do Estado de Minas Gerais",
    lookback_days: int = 7,
    timeout: float = 15.0,
) -> list[dict[str, str]]:
    """Query the public Jornal Minas Gerais (Diário do Executivo) search API for LEMG publications."""
    from datetime import datetime, timedelta, timezone
    from urllib.parse import quote
    import json

    end_dt = datetime.now(timezone.utc)
    start_dt = end_dt - timedelta(days=lookback_days)
    start_str = start_dt.strftime("%Y-%m-%d")
    end_str = end_dt.strftime("%Y-%m-%d")

    with httpx.Client(headers=DEFAULT_HEADERS, follow_redirects=True, timeout=timeout, verify=False) as client:
        auth_resp = client.post(
            "https://www.jornalminasgerais.mg.gov.br/api/v1/Autenticacao/Autenticar",
            json={},
        )
        auth_resp.raise_for_status()
        token = auth_resp.json().get("dados")
        if not token or not isinstance(token, str):
            return []

        q = quote(search_text)
        api_url = (
            "https://www.jornalminasgerais.mg.gov.br/api/v1/Pesquisa/PesquisarJornaisPaginados"
            f"?DataPublicacaoInicial={start_str}&DataPublicacaoFinal={end_str}"
            f"&TextoPesquisa={q}&DiarioExecutivo=true&DiarioMunicipios=false"
            f"&DiarioTerceiros=false&EdicaoExtra=false&DiarioJudiciario=false"
            f"&DiarioLegislativo=false&PaginaAtual=1&TamanhoPagina=20"
        )
        resp = client.get(api_url, headers={"Authorization": f"Bearer {token}"})
        resp.raise_for_status()
        rows = resp.json().get("dados") or []

    results: list[dict[str, str]] = []
    for row in rows:
        raw_txt = row.get("textoResultado") or ""
        clean_txt = re.sub(r"<[^>]+>", " ", raw_txt)
        clean_txt = re.sub(r"\s+", " ", clean_txt).strip()
        if not clean_txt:
            continue

        pub_id = str(row.get("publicacaoId") or "")
        edicao_id = str(row.get("edicaoId") or "")
        pub_date = str(row.get("dataPublicacao") or "")[:10] or end_str
        search_payload = json.dumps(
            {
                "PaginaAtual": 1,
                "TamanhoPagina": 20,
                "textoPesquisa": search_text,
                "dataPublicacaoInicial": pub_date,
                "dataPublicacaoFinal": pub_date,
                "diarioExecutivo": True,
                "diarioMunicipios": False,
                "diarioTerceiros": False,
                "edicaoExtra": False,
                "diarioJudiciario": False,
                "diarioLegislativo": False,
            },
            separators=(",", ":"),
        )
        view_url = f"https://www.jornalminasgerais.mg.gov.br/pesquisa?dadosPesquisa={quote(search_payload)}"
        results.append(
            {
                "pub_id": pub_id,
                "edicao_id": edicao_id,
                "pub_date": pub_date,
                "snippet": clean_txt[:500],
                "url": view_url,
            }
        )
    return results
