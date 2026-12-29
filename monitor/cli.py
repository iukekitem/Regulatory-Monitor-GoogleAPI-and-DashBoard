"""CLI runner for Brazil iGaming & iLottery Regulatory Monitor."""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import yaml

from monitor.ai_filter import GeminiFilter, MIN_CONFIDENCE_THRESHOLD
from monitor.extractor import extract_doc_id, extract_items, sha256_short
from monitor.fetcher import FetchResult, fetch_google_news_rss, fetch_jornal_mg_publications, fetch_page
from monitor.models import ExtractedItem, RunRecord, SourceConfig, SourceHealth, VerifiedUpdate
from monitor.notifier import send_email_digest, send_health_warning_email
from monitor.state import StateStore


ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_SOURCES_FILE = ROOT_DIR / "sources.yaml"
DEFAULT_DATA_DIR = ROOT_DIR / "docs" / "data"


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def load_sources(path: Path = DEFAULT_SOURCES_FILE) -> list[SourceConfig]:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    return [SourceConfig.model_validate(item) for item in raw.get("sources", [])]


def run_monitor(
    schedule: str = "all",
    source_id: Optional[str] = None,
    baseline: bool = False,
    dry_run: bool = False,
    sources_file: Path = DEFAULT_SOURCES_FILE,
    data_dir: Path = DEFAULT_DATA_DIR,
) -> RunRecord:
    all_sources = load_sources(sources_file)
    store = StateStore(data_dir)
    store.ensure_sources_registered(all_sources)

    if source_id:
        selected = [s for s in all_sources if s.id == source_id]
        if not selected:
            raise SystemExit(f"Unknown source id: {source_id}")
    elif schedule == "all":
        selected = all_sources
    else:
        selected = [s for s in all_sources if s.schedule == schedule]

    ai_filter = GeminiFilter()
    started_at = utc_now_iso()
    record = RunRecord(
        run_id=uuid.uuid4().hex[:10],
        started_at=started_at,
        finished_at=started_at,
        schedule=source_id or schedule,
        baseline_mode=baseline,
    )

    if not baseline and not ai_filter.enabled:
        msg = "GEMINI_API_KEY not set: portal snapshots will update, but AI verification & web search are skipped."
        print(f"[WARN] {msg}")
        record.notes.append(msg)

    newly_verified: list[VerifiedUpdate] = []

    # Pre-fetch portal HTTP pages in parallel (~6x faster end-to-end runtime)
    portal_sources = [s for s in selected if s.type not in ("web_search", "jornal_mg")]
    prefetched: dict[str, FetchResult] = {}
    if portal_sources:
        with ThreadPoolExecutor(max_workers=min(8, len(portal_sources))) as pool:
            futures = {s.id: pool.submit(fetch_page, s.url) for s in portal_sources}
            for sid, fut in futures.items():
                prefetched[sid] = fut.result()

    for src in selected:
        record.sources_checked += 1
        now = utc_now_iso()
        prev_health_dict = store.state.get("sources", {}).get(src.id, {})
        prev_last_success = prev_health_dict.get("last_success")

        if src.type == "web_search":
            _process_web_search_source(
                src, store, ai_filter, record, baseline, now, prev_last_success, newly_verified
            )
        elif src.type == "jornal_mg":
            _process_jornal_mg_source(
                src, store, ai_filter, record, baseline, now, prev_last_success, newly_verified
            )
        else:
            _process_portal_source(
                src,
                store,
                ai_filter,
                record,
                baseline,
                now,
                prev_last_success,
                newly_verified,
                prefetched_result=prefetched.get(src.id),
            )

    if newly_verified and not baseline and not dry_run:
        sent, email_msg = send_email_digest(newly_verified, schedule=schedule)
        print(f"[EMAIL] {email_msg}")
        record.notes.append(email_msg)

    # Check for system health issues (3+ failed sources OR 2+ consecutive stalled runs)
    if not baseline and not dry_run:
        health_reasons = _detect_health_warnings(record, store.runs)
        if health_reasons:
            _, warn_msg = send_health_warning_email(record, health_reasons)
            print(f"[HEALTH] {warn_msg}")
            record.notes.append(warn_msg)

    record.finished_at = utc_now_iso()
    if not dry_run:
        store.add_run_record(record)
        store.save()

    print(
        f"\n[SUMMARY] Checked {record.sources_checked} sources "
        f"({record.sources_ok} ok, {record.sources_failed} failed) | "
        f"Candidates: {record.candidates_found} | "
        f"Noise filtered: {record.noise_filtered_out} | "
        f"Verified updates: {record.verified_updates}"
    )
    return record


def _is_stalled_run(run_dict: dict) -> bool:
    return (
        not run_dict.get("baseline_mode", False)
        and (run_dict.get("candidates_found", 0) or 0) > 0
        and (run_dict.get("verified_updates", 0) or 0) == 0
        and (run_dict.get("noise_filtered_out", 0) or 0) == 0
    )


def _detect_health_warnings(current: RunRecord, prior_runs: list[dict]) -> list[str]:
    reasons: list[str] = []
    if current.sources_failed >= 3:
        reasons.append(
            f"{current.sources_failed} of {current.sources_checked} monitored sources failed in this run."
        )
    if _is_stalled_run(current.model_dump()) and prior_runs and _is_stalled_run(prior_runs[0]):
        reasons.append(
            f"AI verification stalled for 2+ consecutive runs ({current.candidates_found} unverified candidate(s) pending)."
        )
    return reasons


def _process_portal_source(
    src: SourceConfig,
    store: StateStore,
    ai_filter: GeminiFilter,
    record: RunRecord,
    baseline: bool,
    now: str,
    prev_last_success: Optional[str],
    newly_verified: list[VerifiedUpdate],
    prefetched_result: Optional[FetchResult] = None,
) -> None:
    print(f"[FETCH] {src.id} ({src.jurisdiction}) -> {src.url}")
    result = prefetched_result if prefetched_result is not None else fetch_page(src.url)
    items = extract_items(result.html, src, final_url=result.final_url) if result.ok else []

    if not result.ok or (not baseline and not items):
        fetch_reason = result.error if not result.ok else "JS-only portal (0 static links extracted)"
        print(f"  [ERROR] {fetch_reason}")
        fallback_note = fetch_reason

        # Automatic sanctioned fallback: if direct fetch is geo-blocked, times out, or is JS-only,
        # query free Google News RSS feeds and filter via Gemini AI.
        if not baseline and ai_filter.enabled:
            print(f"  [FALLBACK] Running Google News RSS + Gemini fallback for {src.agency} ({src.jurisdiction})...")
            fallback_src = src.model_copy(
                update={
                    "search_query": (
                        f'"{src.agency}" OR "{src.jurisdiction}" '
                        f"(apostas OR loteria OR iGaming OR portaria OR edital OR resolução OR credenciamento)"
                    )
                }
            )
            try:
                was_rss_initialized = src.id in store.state.get("web_search_seen", {})
                if not was_rss_initialized:
                    rss_seed = fetch_google_news_rss(
                        query=fallback_src.search_query or "",
                        lookback_days=7,
                        hl="pt-BR",
                        gl="BR",
                        ceid="BR:pt-419",
                        max_items=12,
                    )
                    store.state.setdefault("web_search_seen", {}).setdefault(src.id, [])
                    for item in rss_seed:
                        store.mark_web_search_url_seen(
                            src.id, sha256_short(f"{item['url'].lower()}|{item['title'].lower()}")
                        )
                    fallback_note = (
                        f"Direct fetch failed ({result.error}); RSS fallback initialized "
                        f"({len(rss_seed)} existing items indexed)."
                    )
                    print(f"  [FALLBACK OK] {fallback_note}")
                else:
                    seen_keys = set(store.state.get("web_search_seen", {}).get(src.id, []))
                    findings, evaluated_keys = ai_filter.run_rss_search(
                        fallback_src,
                        lookback_days=7,
                        seen_keys=seen_keys,
                        recent_updates=store.updates[:20],
                    )
                    for key in evaluated_keys:
                        store.mark_web_search_url_seen(src.id, key)
                    added = 0
                    for f in findings:
                        dedup_key = sha256_short(f"{f.url.lower()}|{f.title.lower()}")
                        record.candidates_found += 1
                        update = VerifiedUpdate(
                            id=f"{src.id}-{dedup_key[:8]}",
                            detected_at=now,
                            source_id=src.id,
                            source_name=f"{src.name} (RSS Fallback)",
                            jurisdiction=f.jurisdiction or src.jurisdiction,
                            agency=f.agency or src.agency,
                            schedule=src.schedule,
                            category=f.category,
                            doc_number=f.doc_number,
                            title=f.title,
                            url=f.url,
                            impact_level=f.impact_level,
                            confidence=f.confidence,
                            summary_en=f.summary_en,
                            summary_pt=f.summary_pt,
                            deadlines_en=f.deadlines_en,
                            deadlines_pt=f.deadlines_pt,
                            key_takeaways_en=f.key_takeaways_en,
                            key_takeaways_pt=f.key_takeaways_pt,
                            reason=f.reason,
                            item_key=f"search:{dedup_key}",
                        )
                        if store.add_verified_update(update):
                            store.mark_web_search_url_seen(src.id, dedup_key)
                            added += 1
                            record.verified_updates += 1
                            newly_verified.append(update)
                            print(f"    [VERIFIED FALLBACK] ({src.jurisdiction}) {f.title}")

                    fallback_note = f"Direct fetch skipped ({fetch_reason}); covered via Google News RSS + Gemini fallback."
                    print(f"  [FALLBACK OK] {added} new verified update(s) via Google News RSS.")
                record.sources_ok += 1
                store.update_source_health(
                    SourceHealth(
                        source_id=src.id,
                        name=src.name,
                        jurisdiction=src.jurisdiction,
                        agency=src.agency,
                        schedule=src.schedule,
                        type=src.type,
                        url=src.url,
                        status="warning",
                        last_checked=now,
                        last_success=now,
                        http_status=result.status_code,
                        ssl_fallback_used=result.ssl_fallback_used,
                        items_tracked=len(store.state.get("web_search_seen", {}).get(src.id, [])),
                        error_message=fallback_note,
                    )
                )
                return
            except Exception as exc:
                fallback_note = f"{result.error}; AI search fallback also failed: {exc}"

        record.sources_failed += 1
        store.update_source_health(
            SourceHealth(
                source_id=src.id,
                name=src.name,
                jurisdiction=src.jurisdiction,
                agency=src.agency,
                schedule=src.schedule,
                type=src.type,
                url=src.url,
                status="error",
                last_checked=now,
                last_success=prev_last_success,
                http_status=result.status_code,
                ssl_fallback_used=result.ssl_fallback_used,
                items_tracked=len(store.state.get("seen_items", {}).get(src.id, {})),
                error_message=fallback_note,
            )
        )
        return

    was_initialized = store.is_source_initialized(src.id)
    new_candidates = store.diff_items(src.id, items)

    status = "ok" if items else "warning"
    warning_msg = None if items else "Page loaded, but 0 items extracted (possible JS-only page or layout change)."

    record.sources_ok += 1

    if baseline or not was_initialized:
        # First-time snapshot: seed known items without flooding historical regulations
        store.mark_items_seen(src.id, items)
        mode_label = "baseline" if baseline else "auto-baseline (first run)"
        print(f"  [OK] {mode_label}: indexed {len(items)} items.")
    elif not new_candidates:
        print(f"  [OK] No new items ({len(items)} tracked).")
    else:
        print(f"  [DIFF] {len(new_candidates)} new/changed candidate(s) found.")
        record.candidates_found += len(new_candidates)

        if ai_filter.enabled:
            try:
                verdicts = ai_filter.verify_candidates(src, new_candidates)
                verdict_by_key = {v.item_key: v for v in verdicts}
                accepted = 0
                rejected = 0

                for cand in new_candidates:
                    verdict = verdict_by_key.get(cand.item_key)
                    if verdict and verdict.is_relevant and verdict.confidence >= MIN_CONFIDENCE_THRESHOLD:
                        update = VerifiedUpdate(
                            id=f"{src.id}-{sha256_short(cand.item_key + now)[:8]}",
                            detected_at=now,
                            source_id=src.id,
                            source_name=src.name,
                            jurisdiction=src.jurisdiction,
                            agency=src.agency,
                            schedule=src.schedule,
                            category=verdict.category,
                            doc_number=verdict.doc_number or cand.doc_id,
                            title=verdict.title or cand.title,
                            url=cand.url,
                            impact_level=verdict.impact_level,
                            confidence=verdict.confidence,
                            summary_en=verdict.summary_en,
                            summary_pt=verdict.summary_pt,
                            deadlines_en=verdict.deadlines_en,
                            deadlines_pt=verdict.deadlines_pt,
                            key_takeaways_en=verdict.key_takeaways_en,
                            key_takeaways_pt=verdict.key_takeaways_pt,
                            pdf_parsed=verdict.pdf_parsed,
                            reason=verdict.reason,
                            item_key=cand.item_key,
                        )
                        if store.add_verified_update(update):
                            accepted += 1
                            record.verified_updates += 1
                            newly_verified.append(update)
                            print(f"    [VERIFIED] ({verdict.impact_level.upper()}) {update.title}")
                    else:
                        rejected += 1
                        record.noise_filtered_out += 1

                print(f"  [FILTER] Accepted {accepted}, filtered out {rejected} as noise.")
                store.mark_items_seen(src.id, items)
            except Exception as exc:
                # Do NOT mark new candidates seen if AI verification failed, so next run retries them
                status = "warning"
                warning_msg = f"AI verification error (will retry next run): {exc}"
                print(f"  [WARN] {warning_msg}")
        else:
            # No API key configured: do not emit unverified alerts
            print("  [SKIP] AI filter disabled; skipping alert generation.")

    store.update_source_health(
        SourceHealth(
            source_id=src.id,
            name=src.name,
            jurisdiction=src.jurisdiction,
            agency=src.agency,
            schedule=src.schedule,
            type=src.type,
            url=src.url,
            status=status,
            last_checked=now,
            last_success=now,
            http_status=result.status_code,
            ssl_fallback_used=result.ssl_fallback_used,
            items_tracked=len(store.state.get("seen_items", {}).get(src.id, {})),
            error_message=warning_msg,
        )
    )


def _process_jornal_mg_source(
    src: SourceConfig,
    store: StateStore,
    ai_filter: GeminiFilter,
    record: RunRecord,
    baseline: bool,
    now: str,
    prev_last_success: Optional[str],
    newly_verified: list[VerifiedUpdate],
) -> None:
    print(f"[GAZETTE] {src.id} ({src.jurisdiction}) -> {src.url}")
    try:
        pubs = fetch_jornal_mg_publications(
            search_text=src.search_query or "Loteria do Estado de Minas Gerais",
            lookback_days=7,
        )
    except Exception as exc:
        print(f"  [ERROR] Jornal MG API failed: {exc}")
        record.sources_failed += 1
        store.update_source_health(
            SourceHealth(
                source_id=src.id,
                name=src.name,
                jurisdiction=src.jurisdiction,
                agency=src.agency,
                schedule=src.schedule,
                type=src.type,
                url=src.url,
                status="error",
                last_checked=now,
                last_success=prev_last_success,
                items_tracked=len(store.state.get("seen_items", {}).get(src.id, {})),
                error_message=str(exc),
            )
        )
        return

    items: list[ExtractedItem] = []
    for pub in pubs:
        snippet = pub["snippet"]
        doc_id = extract_doc_id(snippet)
        key_basis = f"{pub['edicao_id']}:{pub['pub_id']}:{pub['pub_date']}" if pub["pub_id"] else sha256_short(snippet)
        item_key = f"jornal_mg:{key_basis}"
        title = doc_id or f"Diário do Executivo MG ({pub['pub_date']}) — {snippet[:90]}"
        items.append(
            ExtractedItem(
                item_key=item_key,
                title=title[:240],
                url=pub["url"],
                kind="link",
                doc_id=doc_id,
                date_hint=pub["pub_date"],
                snippet=snippet,
                content_hash=sha256_short(snippet),
            )
        )

    was_initialized = store.is_source_initialized(src.id)
    new_candidates = store.diff_items(src.id, items)
    record.sources_ok += 1

    if baseline or not was_initialized:
        store.mark_items_seen(src.id, items)
        print(f"  [OK] baseline: indexed {len(items)} gazette item(s).")
    elif not new_candidates:
        print(f"  [OK] No new gazette items ({len(items)} recent checked).")
    else:
        print(f"  [DIFF] {len(new_candidates)} new gazette publication(s) found.")
        record.candidates_found += len(new_candidates)
        if ai_filter.enabled:
            try:
                verdicts = ai_filter.verify_candidates(src, new_candidates)
                verdict_by_key = {v.item_key: v for v in verdicts}
                accepted = 0
                rejected = 0
                for cand in new_candidates:
                    verdict = verdict_by_key.get(cand.item_key)
                    if verdict and verdict.is_relevant and verdict.confidence >= MIN_CONFIDENCE_THRESHOLD:
                        update = VerifiedUpdate(
                            id=f"{src.id}-{sha256_short(cand.item_key + now)[:8]}",
                            detected_at=now,
                            source_id=src.id,
                            source_name=src.name,
                            jurisdiction=src.jurisdiction,
                            agency=src.agency,
                            schedule=src.schedule,
                            category=verdict.category,
                            doc_number=verdict.doc_number or cand.doc_id,
                            title=verdict.title or cand.title,
                            url=cand.url,
                            impact_level=verdict.impact_level,
                            confidence=verdict.confidence,
                            summary_en=verdict.summary_en,
                            summary_pt=verdict.summary_pt,
                            deadlines_en=verdict.deadlines_en,
                            deadlines_pt=verdict.deadlines_pt,
                            key_takeaways_en=verdict.key_takeaways_en,
                            key_takeaways_pt=verdict.key_takeaways_pt,
                            pdf_parsed=False,
                            reason=verdict.reason,
                            item_key=cand.item_key,
                        )
                        if store.add_verified_update(update):
                            accepted += 1
                            record.verified_updates += 1
                            newly_verified.append(update)
                            print(f"    [VERIFIED GAZETTE] ({verdict.impact_level.upper()}) {update.title}")
                    else:
                        rejected += 1
                        record.noise_filtered_out += 1
                print(f"  [FILTER] Accepted {accepted}, filtered out {rejected} as noise.")
                store.mark_items_seen(src.id, items)
            except Exception as exc:
                print(f"  [WARN] AI verification error on Jornal MG (will retry next run): {exc}")
        else:
            print("  [SKIP] AI filter disabled; skipping alert generation.")

    store.update_source_health(
        SourceHealth(
            source_id=src.id,
            name=src.name,
            jurisdiction=src.jurisdiction,
            agency=src.agency,
            schedule=src.schedule,
            type=src.type,
            url=src.url,
            status="ok",
            last_checked=now,
            last_success=now,
            http_status=200,
            items_tracked=len(store.state.get("seen_items", {}).get(src.id, {})),
        )
    )


def _process_web_search_source(
    src: SourceConfig,
    store: StateStore,
    ai_filter: GeminiFilter,
    record: RunRecord,
    baseline: bool,
    now: str,
    prev_last_success: Optional[str],
    newly_verified: list[VerifiedUpdate],
) -> None:
    print(f"[SEARCH] {src.id} ({src.jurisdiction})")
    if baseline or not ai_filter.enabled:
        reason = "Skipped in baseline mode" if baseline else "Requires GEMINI_API_KEY"
        print(f"  [SKIP] {reason}")
        record.sources_ok += 1
        store.update_source_health(
            SourceHealth(
                source_id=src.id,
                name=src.name,
                jurisdiction=src.jurisdiction,
                agency=src.agency,
                schedule=src.schedule,
                type=src.type,
                url=src.url,
                status="ok" if baseline else "warning",
                last_checked=now,
                last_success=now if baseline else prev_last_success,
                items_tracked=len(store.state.get("web_search_seen", {}).get(src.id, [])),
                error_message=None if baseline else reason,
            )
        )
        return

    try:
        was_rss_initialized = src.id in store.state.get("web_search_seen", {})
        if not was_rss_initialized:
            rss_seed = fetch_google_news_rss(
                query=src.search_query or "",
                lookback_days=14,
                hl="pt-BR",
                gl="BR",
                ceid="BR:pt-419",
                max_items=12,
            )
            store.state.setdefault("web_search_seen", {}).setdefault(src.id, [])
            for item in rss_seed:
                store.mark_web_search_url_seen(
                    src.id, sha256_short(f"{item['url'].lower()}|{item['title'].lower()}")
                )
            record.sources_ok += 1
            print(f"  [OK] auto-baseline RSS (first run): indexed {len(rss_seed)} existing items.")
            store.update_source_health(
                SourceHealth(
                    source_id=src.id,
                    name=src.name,
                    jurisdiction=src.jurisdiction,
                    agency=src.agency,
                    schedule=src.schedule,
                    type=src.type,
                    url=src.url,
                    status="ok",
                    last_checked=now,
                    last_success=now,
                    items_tracked=len(store.state.get("web_search_seen", {}).get(src.id, [])),
                )
            )
            return

        seen_keys = set(store.state.get("web_search_seen", {}).get(src.id, []))
        findings, evaluated_keys = ai_filter.run_rss_search(
            src, seen_keys=seen_keys, recent_updates=store.updates[:20]
        )
        for key in evaluated_keys:
            store.mark_web_search_url_seen(src.id, key)
        record.sources_ok += 1
        added = 0
        for f in findings:
            dedup_key = sha256_short(f"{f.url.lower()}|{f.title.lower()}")
            record.candidates_found += 1
            update = VerifiedUpdate(
                id=f"{src.id}-{dedup_key[:8]}",
                detected_at=now,
                source_id=src.id,
                source_name=src.name,
                jurisdiction=f.jurisdiction or src.jurisdiction,
                agency=f.agency or src.agency,
                schedule=src.schedule,
                category=f.category,
                doc_number=f.doc_number,
                title=f.title,
                url=f.url,
                impact_level=f.impact_level,
                confidence=f.confidence,
                summary_en=f.summary_en,
                summary_pt=f.summary_pt,
                deadlines_en=f.deadlines_en,
                deadlines_pt=f.deadlines_pt,
                key_takeaways_en=f.key_takeaways_en,
                key_takeaways_pt=f.key_takeaways_pt,
                reason=f.reason,
                item_key=f"search:{dedup_key}",
            )
            if store.add_verified_update(update):
                store.mark_web_search_url_seen(src.id, dedup_key)
                added += 1
                record.verified_updates += 1
                newly_verified.append(update)
                print(f"    [VERIFIED RSS] ({f.jurisdiction}) {f.title}")

        print(f"  [OK] Google News RSS sweep complete: {added} new verified update(s) ({len(evaluated_keys)} new RSS item(s) checked).")
        store.update_source_health(
            SourceHealth(
                source_id=src.id,
                name=src.name,
                jurisdiction=src.jurisdiction,
                agency=src.agency,
                schedule=src.schedule,
                type=src.type,
                url=src.url,
                status="ok",
                last_checked=now,
                last_success=now,
                items_tracked=len(store.state.get("web_search_seen", {}).get(src.id, [])),
            )
        )
    except Exception as exc:
        print(f"  [ERROR] Web search failed: {exc}")
        record.sources_failed += 1
        store.update_source_health(
            SourceHealth(
                source_id=src.id,
                name=src.name,
                jurisdiction=src.jurisdiction,
                agency=src.agency,
                schedule=src.schedule,
                type=src.type,
                url=src.url,
                status="error",
                last_checked=now,
                last_success=prev_last_success,
                items_tracked=len(store.state.get("web_search_seen", {}).get(src.id, [])),
                error_message=str(exc),
            )
        )


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Brazil iGaming & iLottery Regulatory Monitor"
    )
    parser.add_argument(
        "--schedule",
        choices=["daily", "weekly", "all"],
        default="all",
        help="Which monitoring schedule to run.",
    )
    parser.add_argument(
        "--source",
        default=None,
        help="Run only a single source ID from sources.yaml.",
    )
    parser.add_argument(
        "--baseline",
        action="store_true",
        help="Snapshot current portal items as baseline without emitting alerts.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run without writing state/updates to disk.",
    )
    parser.add_argument(
        "--test-email",
        action="store_true",
        help="Send a sample test email to verify SMTP credentials.",
    )
    parser.add_argument(
        "--send-latest-email",
        action="store_true",
        help="Send an email digest containing the most recent verified update from updates.json.",
    )
    args = parser.parse_args(argv)
    if args.send_latest_email:
        store = StateStore(DEFAULT_DATA_DIR)
        if not store.updates:
            print("[LATEST EMAIL] No verified updates found in docs/data/updates.json.")
            return 1
        latest = VerifiedUpdate.model_validate(store.updates[0])
        sent, msg = send_email_digest([latest], schedule="all")
        print(f"[LATEST EMAIL] {msg}")
        return 0 if sent else 1
    if args.test_email:
        sample = VerifiedUpdate(
            id="test-email-check",
            detected_at=utc_now_iso(),
            source_id="spa_mf_legislacao",
            source_name="SPA/MF — Legislação Directory",
            jurisdiction="Federal",
            agency="Ministry of Finance (SPA/MF)",
            schedule="daily",
            category="Test Alert",
            doc_number="TEST-001",
            title="Test Alert — Brazil Regulatory Radar Email Delivery Verified",
            url="https://www.gov.br/fazenda/pt-br/composicao/orgaos/secretaria-de-premios-e-apostas/apostas-de-quota-fixa/legislacao",
            impact_level="info",
            confidence=1.0,
            summary_en="Your automated email alerts are configured correctly. You will only receive emails when genuine new regulations are verified.",
            summary_pt="Seus alertas automáticos por e-mail estão configurados corretamente. Você só receberá e-mails quando novas regulamentações reais forem verificadas.",
            reason="Manual SMTP test.",
            item_key="test:email",
        )
        sent, msg = send_email_digest([sample], schedule="daily")
        print(f"[TEST EMAIL] {msg}")
        return 0 if sent else 1
    run_monitor(
        schedule=args.schedule,
        source_id=args.source,
        baseline=args.baseline,
        dry_run=args.dry_run,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
