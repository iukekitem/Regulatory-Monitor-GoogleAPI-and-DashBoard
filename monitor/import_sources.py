"""Import & validate regulatory source submissions (CSV from Google Sheets / bulk template) into YAML."""

from __future__ import annotations

import argparse
import csv
import re
import sys
import unicodedata
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

import yaml

from monitor.extractor import extract_items
from monitor.fetcher import fetch_page
from monitor.models import SourceConfig

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_SOURCES_FILE = ROOT_DIR / "sources.yaml"


def slugify(text: str, max_len: int = 40) -> str:
    norm = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "_", norm.lower()).strip("_")
    return slug[:max_len] or "source"


def normalize_url(url: str) -> str:
    try:
        parsed = urlparse((url or "").strip())
        host = parsed.netloc.lower().removeprefix("www.")
        path = parsed.path.rstrip("/")
        return f"{host}{path}".lower()
    except Exception:
        return (url or "").strip().lower().rstrip("/")


def load_existing_sources(path: Path) -> tuple[set[str], set[str]]:
    if not path.exists():
        return set(), set()
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    ids: set[str] = set()
    urls: set[str] = set()
    for item in raw.get("sources", []):
        if item.get("id"):
            ids.add(str(item["id"]))
        if item.get("url"):
            urls.add(normalize_url(str(item["url"])))
    return ids, urls


def row_to_source_dict(row: dict[str, str], used_ids: set[str]) -> Optional[dict]:
    country = (row.get("country") or "").strip()
    jurisdiction = (row.get("jurisdiction") or "Federal / National").strip()
    agency = (row.get("agency") or "").strip()
    source_name = (row.get("source_name") or "").strip()
    url = (row.get("url") or "").strip()
    src_type = (row.get("type") or "portal").strip().lower()
    if src_type not in ("portal", "docs", "web_search"):
        src_type = "portal"
    schedule = (row.get("schedule") or "weekly").strip().lower()
    if schedule not in ("daily", "weekly"):
        schedule = "weekly"

    if not agency or not source_name:
        return None
    if src_type != "web_search" and not url.startswith(("http://", "https://")):
        return None

    jur_label = (
        country
        if not jurisdiction or jurisdiction.lower() == "federal / national"
        else f"{country} — {jurisdiction}" if country else jurisdiction
    )
    base_id = slugify(f"{country[:2]}_{jurisdiction}_{agency}_{source_name}")
    cand_id = base_id
    counter = 2
    while cand_id in used_ids:
        cand_id = f"{base_id}_{counter}"
        counter += 1
    used_ids.add(cand_id)

    region = (row.get("region") or "").strip()
    language = (row.get("language") or "").strip()
    multi_sector = (row.get("multi_sector") or "").strip().lower()
    keywords = (row.get("keywords") or "").strip()
    notes = (row.get("notes") or "").strip()
    owner_name = (row.get("owner_name") or "").strip()
    owner_email = (row.get("owner_email") or "").strip()

    meta_parts = [notes] if notes else []
    if region:
        meta_parts.append(f"Region: {region}")
    if language:
        meta_parts.append(f"Lang: {language}")
    if multi_sector in ("yes", "true", "1"):
        meta_parts.append("Multi-sector portal")
    if keywords:
        meta_parts.append(f"Keywords: {keywords}")
    if owner_name or owner_email:
        meta_parts.append(f"Owner: {owner_name} <{owner_email}>".strip())

    entry: dict = {
        "id": cand_id,
        "name": f"{agency} — {source_name}",
        "jurisdiction": jur_label or "Unknown",
        "agency": agency,
        "schedule": schedule,
        "type": src_type,
        "url": url or "https://news.google.com/",
    }
    if src_type == "web_search":
        kw_expr = " OR ".join(k.strip() for k in keywords.split(",") if k.strip()) or "gaming OR betting OR lottery OR regulation"
        entry["search_query"] = f'"{agency}" OR "{jur_label}" ({kw_expr})'
    else:
        entry["content_selectors"] = ["main", "article", "#content"]
    entry["notes"] = " | ".join(meta_parts)

    # Validate against Pydantic SourceConfig schema
    SourceConfig.model_validate(entry)
    return entry


def import_csv(
    csv_path: Path,
    existing_sources_file: Path = DEFAULT_SOURCES_FILE,
    region_filter: Optional[str] = None,
    status_filter: Optional[str] = None,
    validate_urls: bool = False,
) -> tuple[list[dict], list[str]]:
    used_ids, existing_urls = load_existing_sources(existing_sources_file)
    imported: list[dict] = []
    report: list[str] = []

    with csv_path.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        for line_no, row in enumerate(reader, start=2):
            if region_filter and (row.get("region") or "").strip().lower() != region_filter.lower():
                continue
            if status_filter and (row.get("status") or "").strip().lower() != status_filter.lower():
                continue

            url = (row.get("url") or "").strip()
            norm_u = normalize_url(url)
            if norm_u and norm_u in existing_urls:
                report.append(f"Line {line_no}: SKIPPED duplicate URL ({url})")
                continue

            entry = row_to_source_dict(row, used_ids)
            if not entry:
                report.append(f"Line {line_no}: SKIPPED incomplete row")
                continue

            if norm_u:
                existing_urls.add(norm_u)

            if validate_urls and entry["type"] != "web_search":
                res = fetch_page(entry["url"], timeout=12.0, retries=1)
                if not res.ok:
                    report.append(f"[BLOCKED/ERR] {entry['id']} ({entry['url']}) -> {res.error}")
                else:
                    cfg = SourceConfig.model_validate(entry)
                    items = extract_items(res.html, cfg, final_url=res.final_url)
                    if items:
                        report.append(f"[OK static]   {entry['id']} -> {len(items)} link(s) extracted")
                    else:
                        report.append(f"[JS-ONLY]     {entry['id']} -> 0 static links (needs Playwright or RSS fallback)")

            imported.append(entry)

    return imported, report


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Convert Google Sheets / bulk CSV source submissions into Regulatory Radar YAML."
    )
    parser.add_argument("csv_file", type=Path, help="Path to exported CSV file.")
    parser.add_argument(
        "--existing",
        type=Path,
        default=DEFAULT_SOURCES_FILE,
        help="Existing sources.yaml to deduplicate against (default: sources.yaml).",
    )
    parser.add_argument(
        "--region",
        default=None,
        help='Optional region filter (e.g. "Latin America", "Europe", "United States").',
    )
    parser.add_argument(
        "--status",
        default=None,
        help='Optional status column filter (e.g. "approved" or "pending").',
    )
    parser.add_argument(
        "--validate",
        action="store_true",
        help="Test each URL with httpx to classify as static OK, JS-only, or blocked.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Write generated YAML to this file instead of stdout.",
    )
    args = parser.parse_args(argv)

    if not args.csv_file.exists():
        print(f"[ERROR] CSV file not found: {args.csv_file}", file=sys.stderr)
        return 1

    imported, report = import_csv(
        csv_path=args.csv_file,
        existing_sources_file=args.existing,
        region_filter=args.region,
        status_filter=args.status,
        validate_urls=args.validate,
    )

    for line in report:
        print(line, file=sys.stderr)

    yaml_text = yaml.safe_dump(
        {"sources": imported},
        allow_unicode=True,
        sort_keys=False,
        width=120,
    )

    if args.output:
        args.output.write_text(yaml_text, encoding="utf-8")
        print(f"[OK] Wrote {len(imported)} source(s) to {args.output}", file=sys.stderr)
    else:
        print(yaml_text)

    return 0


if __name__ == "__main__":
    sys.exit(main())
