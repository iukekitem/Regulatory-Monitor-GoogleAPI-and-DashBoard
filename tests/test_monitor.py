"""Unit tests for the Brazil iGaming & iLottery Regulatory Monitor."""

from pathlib import Path
from unittest.mock import patch

from monitor.ai_filter import CandidateVerdict, _extract_json_array
from monitor.cli import load_sources, run_monitor
from monitor.extractor import canonicalize_url, extract_doc_id, extract_items
from monitor.fetcher import FetchResult
from monitor.models import SourceConfig, VerifiedUpdate
from monitor.state import StateStore


SAMPLE_PORTAL_HTML = """
<html>
  <body>
    <header><nav><a href="/home">Início</a><a href="/contato">Contato</a></nav></header>
    <main id="content-core">
      <h1>Legislação SPA/MF</h1>
      <ul>
        <li>
          <a href="/legislacao/portaria-1234-2026?utm_source=portal&amp;ts=999">
            Portaria SPA/MF nº 1.234/2026 - Regras de Compliance
          </a>
          <span>Publicado em 28/11/2026</span>
        </li>
        <li>
          <a href="/sobre">Saiba mais</a>
        </li>
      </ul>
    </main>
    <footer><a href="/privacidade">Política de Privacidade</a></footer>
  </body>
</html>
"""

SAMPLE_DOCS_HTML = """
<html>
  <body>
    <main>
      <h2 id="endpoints">Endpoints v2.1</h2>
      <p>POST /api/v2/apostas — Envio diário de bilhetes ao SIGAP.</p>
      <h2 id="changelog">Changelog</h2>
      <p>2026-11-28: Adicionado campo obrigatorio cpf_apostador.</p>
    </main>
  </body>
</html>
"""


def test_sources_yaml_loads_all_configured_sources():
    sources = load_sources()
    assert len(sources) == 19
    daily = [s for s in sources if s.schedule == "daily"]
    weekly = [s for s in sources if s.schedule == "weekly"]
    assert len(daily) == 4
    assert len(weekly) == 15


def test_canonicalize_url_strips_volatile_params():
    url = canonicalize_url(
        "legislacao/portaria?id=42&utm_source=mail&ts=12345#top",
        "https://www.gov.br/fazenda/",
    )
    assert url == "https://www.gov.br/fazenda/legislacao/portaria?id=42"


def test_extract_portal_items_strips_noise_and_finds_doc_id():
    src = SourceConfig(
        id="spa_test",
        name="SPA Test",
        jurisdiction="Federal",
        agency="SPA/MF",
        schedule="daily",
        type="portal",
        url="https://www.gov.br/fazenda/legislacao",
        content_selectors=["#content-core"],
    )
    items = extract_items(SAMPLE_PORTAL_HTML, src)
    assert len(items) == 1
    assert items[0].doc_id == "Portaria SPA/MF nº 1.234/2026"
    assert items[0].date_hint == "28/11/2026"
    assert "utm_source" not in items[0].url


def test_extract_docs_sections_detects_content_changes():
    src = SourceConfig(
        id="sigap_test",
        name="SIGAP Docs",
        jurisdiction="Federal",
        agency="SERPRO",
        schedule="daily",
        type="docs",
        url="https://documentacao-sigap-rec.ni.estaleiro.serpro.gov.br/",
        content_selectors=["main"],
    )
    items_v1 = extract_items(SAMPLE_DOCS_HTML, src)
    updated_html = SAMPLE_DOCS_HTML.replace("cpf_apostador", "cpf_apostador e data_hora_utc")
    items_v2 = extract_items(updated_html, src)

    assert len(items_v1) == 2
    by_key_v1 = {i.item_key: i.content_hash for i in items_v1}
    by_key_v2 = {i.item_key: i.content_hash for i in items_v2}

    # Endpoints unchanged, changelog changed
    assert by_key_v1[items_v1[0].item_key] == by_key_v2[items_v1[0].item_key]
    assert by_key_v1[items_v1[1].item_key] != by_key_v2[items_v1[1].item_key]


def test_state_store_diff_and_dedup(tmp_path: Path):
    store = StateStore(tmp_path)
    src = SourceConfig(
        id="spa_test",
        name="SPA Test",
        jurisdiction="Federal",
        agency="SPA/MF",
        schedule="daily",
        type="portal",
        url="https://www.gov.br/fazenda/legislacao",
        content_selectors=["#content-core"],
    )
    items = extract_items(SAMPLE_PORTAL_HTML, src)
    assert len(store.diff_items("spa_test", items)) == 1
    store.mark_items_seen("spa_test", items)
    assert store.diff_items("spa_test", items) == []

    u = VerifiedUpdate(
        id="u1",
        detected_at="2026-11-28T11:00:00+00:00",
        source_id="spa_test",
        source_name="SPA Test",
        jurisdiction="Federal",
        agency="SPA/MF",
        schedule="daily",
        category="Portaria",
        doc_number="Portaria SPA/MF nº 1.234/2026",
        title="Portaria 1234",
        url=items[0].url,
        impact_level="high",
        confidence=0.95,
        summary_en="New compliance rules.",
        summary_pt="Novas regras de compliance.",
        reason="Official SPA/MF ordinance.",
        item_key=items[0].item_key,
    )
    assert store.add_verified_update(u) is True
    assert store.add_verified_update(u) is False  # Deduplicated
    store.save()
    feed_xml = (tmp_path.parent / "feed.xml").read_text(encoding="utf-8")
    assert "<rss version=\"2.0\">" in feed_xml
    assert "Portaria 1234" in feed_xml


def test_extract_json_array_helper():
    raw = 'Here are the findings:\n```json\n[{"title": "Portaria 1"}]\n```'
    assert _extract_json_array(raw) == '[{"title": "Portaria 1"}]'


def test_end_to_end_ai_filtering_blocks_noise(tmp_path: Path):
    sources_yaml = tmp_path / "sources.yaml"
    sources_yaml.write_text(
        """
sources:
  - id: test_portal
    name: "Test Portal"
    jurisdiction: "Federal"
    agency: "SPA/MF"
    schedule: "daily"
    type: "portal"
    url: "https://example.gov.br/legislacao"
    content_selectors: ["#content-core"]
""",
        encoding="utf-8",
    )
    data_dir = tmp_path / "data"

    # 1) Baseline run with empty page
    with patch(
        "monitor.cli.fetch_page",
        return_value=FetchResult(
            url="https://example.gov.br/legislacao",
            final_url="https://example.gov.br/legislacao",
            status_code=200,
            html="<main id='content-core'><a href='/old'>Portaria Antiga 10/2024</a></main>",
            ok=True,
        ),
    ):
        rec1 = run_monitor(schedule="daily", baseline=True, sources_file=sources_yaml, data_dir=data_dir)
        assert rec1.verified_updates == 0

    # 2) Live run adds 1 real regulation + 1 noisy banner link
    new_html = """
    <main id="content-core">
      <a href="/old">Portaria Antiga 10/2024</a>
      <a href="/new-portaria">Portaria SPA/MF nº 99/2026 - Novas Regras iGaming</a>
      <a href="/banner-feriado">Aviso de Feriado Bancário Nacional</a>
    </main>
    """
    fake_verdicts = [
        CandidateVerdict(
            item_key="link:https://example.gov.br/new-portaria",
            is_relevant=True,
            confidence=0.96,
            category="Portaria",
            doc_number="Portaria SPA/MF nº 99/2026",
            title="Portaria SPA/MF nº 99/2026 - Novas Regras iGaming",
            impact_level="high",
            summary_en="Introduces new iGaming compliance requirements.",
            summary_pt="Introduz novos requisitos de compliance para iGaming.",
            reason="Binding SPA/MF ordinance for betting operators.",
        ),
        CandidateVerdict(
            item_key="link:https://example.gov.br/banner-feriado",
            is_relevant=False,
            confidence=0.98,
            category="Noise",
            title="Aviso de Feriado Bancário Nacional",
            impact_level="info",
            summary_en="Bank holiday notice.",
            summary_pt="Aviso de feriado.",
            reason="Not related to iGaming or lottery regulations.",
        ),
    ]

    with (
        patch(
            "monitor.cli.fetch_page",
            return_value=FetchResult(
                url="https://example.gov.br/legislacao",
                final_url="https://example.gov.br/legislacao",
                status_code=200,
                html=new_html,
                ok=True,
            ),
        ),
        patch("monitor.ai_filter.GeminiFilter.enabled", True),
        patch("monitor.ai_filter.GeminiFilter.verify_candidates", return_value=fake_verdicts),
        patch("monitor.cli.send_email_digest", return_value=(True, "Sent")) as mock_email,
    ):
        rec2 = run_monitor(schedule="daily", baseline=False, sources_file=sources_yaml, data_dir=data_dir)
        assert rec2.candidates_found == 2
        assert rec2.verified_updates == 1
        assert rec2.noise_filtered_out == 1
        assert mock_email.call_count == 1
        sent_updates = mock_email.call_args.args[0]
        assert len(sent_updates) == 1
        assert sent_updates[0].doc_number == "Portaria SPA/MF nº 99/2026"


def test_email_notifier_skips_when_empty_and_sends_html_digest(monkeypatch):
    from monitor.notifier import build_email_message, send_email_digest

    sent, msg = send_email_digest([], schedule="daily")
    assert sent is False
    assert "No verified updates" in msg

    sample = VerifiedUpdate(
        id="u1",
        detected_at="2026-11-28T11:00:00+00:00",
        source_id="spa_mf_legislacao",
        source_name="SPA/MF — Legislação",
        jurisdiction="Federal",
        agency="SPA/MF",
        schedule="daily",
        category="Portaria",
        doc_number="Portaria SPA/MF nº 99/2026",
        title="Novas Regras iGaming",
        url="https://www.gov.br/fazenda/portaria-99",
        impact_level="high",
        confidence=0.95,
        summary_en="New binding rules for operators.",
        summary_pt="Novas regras obrigatórias para operadores.",
        deadlines_en="Effective January 15, 2027",
        key_takeaways_en=["Mandatory CNAE code update", "Quarterly SIGAP reporting"],
        pdf_parsed=True,
        reason="Official ordinance.",
        item_key="link:https://www.gov.br/fazenda/portaria-99",
    )
    email_msg = build_email_message(
        [sample],
        schedule="daily",
        sender="alerts@gmail.com",
        recipients=["compliance@company.com"],
        dashboard_url="https://user.github.io/regulatory-radar/",
    )
    assert "[HIGH IMPACT · 1] [Regulatory Radar] 1 New Federal" in email_msg["Subject"]
    html_body = email_msg.get_body(preferencelist=("html",)).get_content()
    assert "Portaria SPA/MF nº 99/2026" in html_body
    assert "Effective January 15, 2027" in html_body
    assert "Mandatory CNAE code update" in html_body
    assert "PDF Verified" in html_body

    monkeypatch.setenv("SMTP_USERNAME", "alerts@gmail.com")
    monkeypatch.setenv("SMTP_PASSWORD", "app-pass-1234")
    monkeypatch.setenv("ALERT_EMAIL_TO", "compliance@company.com")
    with patch("monitor.notifier.smtplib.SMTP") as mock_smtp:
        ok, status_msg = send_email_digest([sample], schedule="daily")
        assert ok is True
        assert "1 recipient(s)" in status_msg
        assert "compliance@company.com" not in status_msg  # PII redacted from public logs
        assert mock_smtp.return_value.__enter__.return_value.send_message.called


def test_unreachable_portal_triggers_ai_search_fallback(tmp_path: Path):
    from monitor.ai_filter import WebSearchFinding

    sources_yaml = tmp_path / "sources.yaml"
    sources_yaml.write_text(
        """
sources:
  - id: mg_blocked
    name: "Loteria Mineira (LEMG)"
    jurisdiction: "Minas Gerais"
    agency: "LEMG"
    schedule: "weekly"
    type: "portal"
    url: "http://www.loteriamineira.mg.gov.br/"
""",
        encoding="utf-8",
    )
    data_dir = tmp_path / "data"
    seed_store = StateStore(data_dir)
    seed_store.mark_web_search_url_seen("mg_blocked", "initial-seed")
    seed_store.save()
    fake_finding = WebSearchFinding(
        jurisdiction="Minas Gerais",
        agency="LEMG",
        category="Edital",
        doc_number="Edital LEMG 05/2026",
        title="LEMG publica novo edital de credenciamento",
        url="https://www.mg.gov.br/lemg/edital-05-2026",
        impact_level="high",
        confidence=0.92,
        summary_en="LEMG published a new licensing edital.",
        summary_pt="LEMG publicou novo edital de credenciamento.",
        reason="Official state lottery accreditation notice.",
    )

    with (
        patch(
            "monitor.cli.fetch_page",
            return_value=FetchResult(
                url="http://www.loteriamineira.mg.gov.br/",
                final_url="http://www.loteriamineira.mg.gov.br/",
                status_code=403,
                html="",
                ok=False,
                error="HTTP 403",
            ),
        ),
        patch("monitor.ai_filter.GeminiFilter.enabled", True),
        patch("monitor.ai_filter.GeminiFilter.run_rss_search", return_value=([fake_finding], ["k1"])),
        patch("monitor.cli.send_email_digest", return_value=(True, "Sent")) as mock_email,
    ):
        rec = run_monitor(schedule="all", baseline=False, sources_file=sources_yaml, data_dir=data_dir)
        assert rec.sources_ok == 1
        assert rec.sources_failed == 0
        assert rec.verified_updates == 1
        assert mock_email.call_count == 1


def test_health_warning_detection_for_failures_and_stalls():
    from monitor.cli import _detect_health_warnings
    from monitor.models import RunRecord

    stalled_now = RunRecord(
        run_id="r2",
        started_at="2026-12-09T11:00:00+00:00",
        finished_at="2026-12-09T11:01:00+00:00",
        schedule="all",
        sources_checked=19,
        sources_ok=16,
        sources_failed=3,
        candidates_found=6,
        noise_filtered_out=0,
        verified_updates=0,
    )
    prior_stalled = [
        {
            "baseline_mode": False,
            "candidates_found": 6,
            "verified_updates": 0,
            "noise_filtered_out": 0,
        }
    ]
    reasons = _detect_health_warnings(stalled_now, prior_stalled)
    assert len(reasons) == 2
    assert any("3 of 19" in r for r in reasons)
    assert any("stalled" in r for r in reasons)
