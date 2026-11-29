"""Targeted HTML extraction and noise stripping (Layer 1 & Layer 2 anti-false-positive)."""

from __future__ import annotations

import hashlib
import re
from typing import Optional
from urllib.parse import urljoin, urlparse, urlunparse, parse_qsl, urlencode

from bs4 import BeautifulSoup, Tag

from monitor.models import ExtractedItem, SourceConfig


# Boilerplate / volatile elements to strip before extracting items
NOISE_SELECTORS = [
    "script",
    "style",
    "noscript",
    "iframe",
    "svg",
    "nav",
    "header",
    "footer",
    "aside",
    ".breadcrumb",
    ".breadcrumbs",
    "#breadcrumbs",
    ".cookie-banner",
    ".cookies",
    ".lgpd",
    ".social-links",
    ".share",
    ".pagination",
    ".vlibras",
    "[role='navigation']",
    "[role='banner']",
    "[role='contentinfo']",
]

# Query parameters that are session/tracking noise and cause false positives
VOLATILE_QUERY_PARAMS = {
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_term",
    "utm_content",
    "fbclid",
    "gclid",
    "sessionid",
    "jsessionid",
    "phpsessid",
    "t",
    "ts",
    "timestamp",
    "_",
}

# Common Brazilian regulatory document identifier patterns
DOC_ID_RE = re.compile(
    r"\b("
    r"Portaria(?:\s+Normativa)?(?:\s+SPA/MF)?\s*(?:n[º°.]?\s*)?\d[\d./-]*"
    r"|Instru[çc][ãa]o\s+Normativa\s*(?:n[º°.]?\s*)?\d[\d./-]*"
    r"|Resolu[çc][ãa]o\s*(?:n[º°.]?\s*)?\d[\d./-]*"
    r"|Decreto\s*(?:n[º°.]?\s*)?\d[\d./-]*"
    r"|Lei(?:\s+Complementar)?\s*(?:n[º°.]?\s*)?\d[\d./-]*"
    r"|Edital(?:\s+de\s+Credenciamento)?\s*(?:n[º°.]?\s*)?\d[\d./-]*"
    r"|Ato\s+Normativo\s*(?:n[º°.]?\s*)?\d[\d./-]*"
    r"|Nota\s+T[ée]cnica\s*(?:n[º°.]?\s*)?\d[\d./-]*"
    r"|Delibera[çc][ãa]o\s*(?:n[º°.]?\s*)?\d[\d./-]*"
    r"|v\d+\.\d+(?:\.\d+)?"
    r")\b",
    re.IGNORECASE,
)

DATE_RE = re.compile(
    r"\b(\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{4}-\d{2}-\d{2})\b"
)

# Navigation/UI link labels to ignore completely
IGNORED_LINK_TEXTS = {
    "início",
    "home",
    "voltar",
    "topo",
    "ir para o conteúdo",
    "ir para o menu",
    "acessibilidade",
    "mapa do site",
    "contato",
    "fale conosco",
    "ouvidoria",
    "transparência",
    "política de privacidade",
    "termos de uso",
    "saiba mais",
    "leia mais",
    "clique aqui",
    "anterior",
    "próximo",
    "próxima",
    "entrar",
    "login",
    "buscar",
    "pesquisar",
}


def normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def canonicalize_url(raw_url: str, base_url: str) -> str:
    """Resolve relative URLs and strip tracking/session query parameters and fragments."""
    joined = urljoin(base_url, raw_url.strip())
    parsed = urlparse(joined)
    filtered_query = [
        (k, v)
        for k, v in parse_qsl(parsed.query, keep_blank_values=False)
        if k.lower() not in VOLATILE_QUERY_PARAMS
    ]
    cleaned = parsed._replace(
        scheme=parsed.scheme.lower(),
        netloc=parsed.netloc.lower(),
        query=urlencode(filtered_query),
        fragment="",
    )
    return urlunparse(cleaned)


def sha256_short(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def extract_doc_id(text: str) -> Optional[str]:
    match = DOC_ID_RE.search(text)
    if match:
        return normalize_whitespace(match.group(1))
    return None


def extract_date_hint(text: str) -> Optional[str]:
    match = DATE_RE.search(text)
    if match:
        return match.group(1)
    return None


def _select_main_container(soup: BeautifulSoup, selectors: list[str]) -> Tag:
    for selector in selectors:
        found = soup.select_one(selector)
        if found and len(normalize_whitespace(found.get_text(" "))) > 80:
            return found
    for fallback in ("main", "article", "#content", ".content", "body"):
        found = soup.select_one(fallback)
        if found:
            return found
    return soup


def _strip_noise(container: Tag) -> None:
    for selector in NOISE_SELECTORS:
        for el in container.select(selector):
            el.decompose()


def _extract_portal_links(container: Tag, base_url: str) -> list[ExtractedItem]:
    items: list[ExtractedItem] = []
    seen_keys: set[str] = set()

    for a in container.find_all("a", href=True):
        href = a.get("href", "").strip()
        if not href or href.startswith(("#", "javascript:", "mailto:", "tel:")):
            continue

        title = normalize_whitespace(a.get_text(" "))
        if not title:
            title = normalize_whitespace(a.get("title", "") or a.get("aria-label", ""))
        if len(title) < 6:
            continue
        if title.lower() in IGNORED_LINK_TEXTS:
            continue

        canonical = canonicalize_url(href, base_url)
        if canonical in seen_keys:
            continue
        seen_keys.add(canonical)

        # Grab limited surrounding context (e.g. parent <li>, <tr>, or <p>) for dates & summaries
        parent = a.find_parent(["li", "tr", "article", "p", "div"])
        snippet = ""
        if parent:
            parent_text = normalize_whitespace(parent.get_text(" "))
            if len(parent_text) <= 450:
                snippet = parent_text
            else:
                snippet = parent_text[:450] + "…"

        combined = f"{title} {snippet}"
        doc_id = extract_doc_id(combined)
        date_hint = extract_date_hint(combined)
        content_hash = sha256_short(f"{canonical}|{title.lower()}|{doc_id or ''}")

        items.append(
            ExtractedItem(
                item_key=f"link:{canonical}",
                title=title[:240],
                url=canonical,
                kind="link",
                doc_id=doc_id,
                date_hint=date_hint,
                snippet=snippet,
                content_hash=content_hash,
            )
        )

    return items


def _extract_docs_sections(container: Tag, base_url: str) -> list[ExtractedItem]:
    """For technical docs (like SIGAP API / Modelo de Dados), hash each heading section."""
    items: list[ExtractedItem] = []
    headings = container.find_all(["h1", "h2", "h3"])

    if not headings:
        full_text = normalize_whitespace(container.get_text(" "))
        if full_text:
            items.append(
                ExtractedItem(
                    item_key=f"section:{base_url}#root",
                    title="Page Content",
                    url=base_url,
                    kind="section",
                    doc_id=extract_doc_id(full_text),
                    date_hint=extract_date_hint(full_text),
                    snippet=full_text[:500],
                    content_hash=sha256_short(full_text),
                )
            )
        return items

    seen_keys: set[str] = set()
    for heading in headings:
        title = normalize_whitespace(heading.get_text(" "))
        if len(title) < 3:
            continue

        section_chunks = [title]
        for sib in heading.find_next_siblings():
            if isinstance(sib, Tag) and sib.name in ("h1", "h2", "h3"):
                break
            chunk_text = normalize_whitespace(sib.get_text(" ") if isinstance(sib, Tag) else str(sib))
            if chunk_text:
                section_chunks.append(chunk_text)

        section_text = " ".join(section_chunks)
        anchor = heading.get("id") or sha256_short(title.lower())[:8]
        item_key = f"section:{base_url}#{anchor}"
        if item_key in seen_keys:
            continue
        seen_keys.add(item_key)

        items.append(
            ExtractedItem(
                item_key=item_key,
                title=title[:200],
                url=f"{base_url}#{anchor}" if heading.get("id") else base_url,
                kind="section",
                doc_id=extract_doc_id(section_text),
                date_hint=extract_date_hint(section_text),
                snippet=section_text[:500],
                content_hash=sha256_short(section_text),
            )
        )

    return items


def extract_items(html: str, source: SourceConfig, final_url: Optional[str] = None) -> list[ExtractedItem]:
    """Extract structured candidate items from a fetched HTML page."""
    if not html:
        return []

    base_url = final_url or source.url
    soup = BeautifulSoup(html, "lxml")
    container = _select_main_container(soup, source.content_selectors)
    _strip_noise(container)

    links = _extract_portal_links(container, base_url)
    if source.type == "docs":
        sections = _extract_docs_sections(container, base_url)
        return sections + links

    return links
