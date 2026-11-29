"""Persistent JSON state store (saved in docs/data/ for zero-backend GitHub Pages)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from monitor.models import ExtractedItem, RunRecord, SourceConfig, SourceHealth, VerifiedUpdate


class StateStore:
    def __init__(self, data_dir: Path) -> None:
        self.data_dir = data_dir
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.state_path = self.data_dir / "state.json"
        self.updates_path = self.data_dir / "updates.json"
        self.runs_path = self.data_dir / "runs.json"

        self.state: dict[str, Any] = self._load_json(
            self.state_path,
            default={"sources": {}, "seen_items": {}, "web_search_seen": {}},
        )
        self.updates: list[dict[str, Any]] = self._load_json(self.updates_path, default=[])
        self.runs: list[dict[str, Any]] = self._load_json(self.runs_path, default=[])

    @staticmethod
    def _load_json(path: Path, default: Any) -> Any:
        if not path.exists():
            return default
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return default

    def save(self) -> None:
        self.state_path.write_text(
            json.dumps(self.state, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        self.updates_path.write_text(
            json.dumps(self.updates, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        self.runs_path.write_text(
            json.dumps(self.runs[:50], ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def ensure_sources_registered(self, sources: list[SourceConfig]) -> None:
        sources_map = self.state.setdefault("sources", {})
        for src in sources:
            if src.id not in sources_map:
                health = SourceHealth(
                    source_id=src.id,
                    name=src.name,
                    jurisdiction=src.jurisdiction,
                    agency=src.agency,
                    schedule=src.schedule,
                    type=src.type,
                    url=src.url,
                )
                sources_map[src.id] = health.model_dump()
            else:
                # Keep config metadata synced if sources.yaml was edited
                sources_map[src.id].update(
                    {
                        "name": src.name,
                        "jurisdiction": src.jurisdiction,
                        "agency": src.agency,
                        "schedule": src.schedule,
                        "type": src.type,
                        "url": src.url,
                    }
                )

    def update_source_health(self, health: SourceHealth) -> None:
        self.state.setdefault("sources", {})[health.source_id] = health.model_dump()

    def is_source_initialized(self, source_id: str) -> bool:
        return source_id in self.state.get("seen_items", {})

    def diff_items(self, source_id: str, current_items: list[ExtractedItem]) -> list[ExtractedItem]:
        """Return only items that are new or whose content hash genuinely changed."""
        seen_for_source: dict[str, str] = self.state.setdefault("seen_items", {}).get(source_id, {})
        changed: list[ExtractedItem] = []

        for item in current_items:
            prev_hash = seen_for_source.get(item.item_key)
            if prev_hash is None:
                changed.append(item)
            elif item.kind == "section" and prev_hash != item.content_hash:
                # For technical docs sections, alert when section content changes
                changed.append(item)

        return changed

    def mark_items_seen(self, source_id: str, items: list[ExtractedItem]) -> None:
        seen_for_source: dict[str, str] = self.state.setdefault("seen_items", {}).setdefault(source_id, {})
        for item in items:
            seen_for_source[item.item_key] = item.content_hash

    def is_web_search_url_seen(self, source_id: str, key: str) -> bool:
        return key in self.state.setdefault("web_search_seen", {}).setdefault(source_id, [])

    def mark_web_search_url_seen(self, source_id: str, key: str) -> None:
        bucket: list[str] = self.state.setdefault("web_search_seen", {}).setdefault(source_id, [])
        if key not in bucket:
            bucket.append(key)

    def add_verified_update(self, update: VerifiedUpdate) -> bool:
        """Append update if not already present (dedup by item_key or url+title)."""
        for existing in self.updates:
            if existing.get("item_key") == update.item_key and existing.get("source_id") == update.source_id:
                return False
            if existing.get("url") == update.url and existing.get("title", "").lower() == update.title.lower():
                return False
        self.updates.insert(0, update.model_dump())
        return True

    def add_run_record(self, record: RunRecord) -> None:
        self.runs.insert(0, record.model_dump())
