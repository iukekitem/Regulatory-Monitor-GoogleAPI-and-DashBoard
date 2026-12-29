"""Data models for regulatory monitoring state, extractions, and verified updates."""

from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field


ScheduleType = Literal["daily", "weekly"]
SourceType = Literal["portal", "docs", "web_search", "jornal_mg"]
ImpactLevel = Literal["high", "medium", "info"]
HealthStatus = Literal["ok", "warning", "error", "never_run"]


class SourceConfig(BaseModel):
    id: str
    name: str
    jurisdiction: str
    agency: str
    schedule: ScheduleType
    type: SourceType = "portal"
    url: str
    content_selectors: list[str] = Field(default_factory=list)
    search_query: Optional[str] = None
    notes: str = ""


class ExtractedItem(BaseModel):
    """A single candidate regulatory link or documentation section extracted from a page."""

    item_key: str  # Stable deduplication key (canonical URL or section anchor)
    title: str
    url: str
    kind: Literal["link", "section"] = "link"
    doc_id: Optional[str] = None
    date_hint: Optional[str] = None
    snippet: str = ""
    content_hash: str


class SourceHealth(BaseModel):
    source_id: str
    name: str
    jurisdiction: str
    agency: str
    schedule: ScheduleType
    type: SourceType
    url: str
    status: HealthStatus = "never_run"
    last_checked: Optional[str] = None
    last_success: Optional[str] = None
    http_status: Optional[int] = None
    ssl_fallback_used: bool = False
    items_tracked: int = 0
    error_message: Optional[str] = None


class VerifiedUpdate(BaseModel):
    """A confirmed, AI-vetted regulatory update displayed on the dashboard."""

    id: str
    detected_at: str
    source_id: str
    source_name: str
    jurisdiction: str
    agency: str
    schedule: ScheduleType
    category: str  # e.g. "Portaria", "SIGAP Technical", "Edital / Accreditation", "Resolution", "Law / Decree"
    doc_number: Optional[str] = None
    title: str
    url: str
    impact_level: ImpactLevel = "medium"
    confidence: float = 0.0
    summary_en: str
    summary_pt: str
    deadlines_en: Optional[str] = None
    deadlines_pt: Optional[str] = None
    key_takeaways_en: list[str] = Field(default_factory=list)
    key_takeaways_pt: list[str] = Field(default_factory=list)
    pdf_parsed: bool = False
    reason: str = ""
    item_key: str


class RunRecord(BaseModel):
    """Audit log of each scheduled or manual monitoring run."""

    run_id: str
    started_at: str
    finished_at: str
    schedule: str
    baseline_mode: bool = False
    sources_checked: int = 0
    sources_ok: int = 0
    sources_failed: int = 0
    candidates_found: int = 0
    noise_filtered_out: int = 0
    verified_updates: int = 0
    notes: list[str] = Field(default_factory=list)
