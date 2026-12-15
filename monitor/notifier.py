"""Email digest and system health notifications (zero-spam, PII-safe logging)."""

from __future__ import annotations

import html
import os
import smtplib
from datetime import datetime, timezone
from email.message import EmailMessage
from typing import Optional

from monitor.models import RunRecord, VerifiedUpdate


IMPACT_ORDER = ("high", "medium", "info")
IMPACT_META = {
    "high": ("HIGH IMPACT", "#991b1b", "#fee2e2", "#dc2626"),
    "medium": ("MEDIUM IMPACT", "#92400e", "#fef3c7", "#d97706"),
    "info": ("INFO / INTERNAL", "#075985", "#e0f2fe", "#0284c7"),
}


def _get_smtp_config() -> Optional[dict]:
    smtp_user = os.getenv("SMTP_USERNAME", "").strip()
    smtp_pass = os.getenv("SMTP_PASSWORD", "").strip()
    to_raw = os.getenv("ALERT_EMAIL_TO", "").strip()
    if not (smtp_user and smtp_pass and to_raw):
        return None
    recipients = [addr.strip() for addr in to_raw.split(",") if addr.strip()]
    if not recipients:
        return None
    return {
        "user": smtp_user,
        "password": smtp_pass,
        "recipients": recipients,
        "host": os.getenv("SMTP_HOST", "smtp.gmail.com").strip() or "smtp.gmail.com",
        "port": int(os.getenv("SMTP_PORT", "587").strip() or "587"),
        "dashboard_url": os.getenv("DASHBOARD_URL", "").strip() or None,
    }


def _send_smtp(msg: EmailMessage, cfg: dict) -> None:
    with smtplib.SMTP(cfg["host"], cfg["port"], timeout=20) as server:
        server.ehlo()
        server.starttls()
        server.ehlo()
        server.login(cfg["user"], cfg["password"])
        server.send_message(msg)


def _render_update_card_html(u: VerifiedUpdate) -> str:
    label, fg, bg, border = IMPACT_META.get(u.impact_level, IMPACT_META["medium"])
    doc_badge = (
        f'<span style="background:#dcfce7;color:#166534;padding:2px 8px;border-radius:12px;'
        f'font-size:12px;font-weight:600;margin-left:6px;">{html.escape(u.doc_number)}</span>'
        if u.doc_number
        else ""
    )
    pdf_badge = (
        '<span style="background:#e0f2fe;color:#0369a1;padding:2px 8px;border-radius:12px;'
        'font-size:11px;font-weight:600;margin-left:6px;">PDF Verified</span>'
        if u.pdf_parsed
        else ""
    )

    callout_parts: list[str] = []
    if u.deadlines_en or u.deadlines_pt:
        dl = u.deadlines_en or u.deadlines_pt or ""
        callout_parts.append(
            f'<div style="margin-bottom:6px;"><strong>Compliance Deadline:</strong> {html.escape(dl)}</div>'
        )
    if u.key_takeaways_en:
        items_html = "".join(f"<li>{html.escape(t)}</li>" for t in u.key_takeaways_en[:3])
        callout_parts.append(
            f'<div><strong>Key Takeaways:</strong><ul style="margin:4px 0 0 18px;padding:0;">{items_html}</ul></div>'
        )

    callout_html = (
        f'<div style="background:#f0f9ff;border-left:3px solid #0284c7;border-radius:6px;'
        f'padding:10px 12px;margin:10px 0 12px 0;font-size:13px;color:#0c4a6e;">'
        f"{''.join(callout_parts)}</div>"
        if callout_parts
        else ""
    )

    return f"""
    <div style="border:1px solid #e2e8f0;border-left:4px solid {border};border-radius:10px;padding:16px;margin-bottom:14px;background:#ffffff;">
      <div style="margin-bottom:8px;">
        <span style="background:{bg};color:{fg};padding:2px 8px;border-radius:12px;font-size:11px;font-weight:700;">
          {html.escape(label)}
        </span>
        <span style="background:#f1f5f9;color:#334155;padding:2px 8px;border-radius:12px;font-size:12px;font-weight:600;margin-left:6px;">
          {html.escape(u.jurisdiction)} · {html.escape(u.agency)}
        </span>
        {doc_badge}
        {pdf_badge}
      </div>
      <h3 style="margin:0 0 8px 0;font-size:16px;color:#0f172a;">
        <a href="{html.escape(u.url)}" style="color:#0f172a;text-decoration:none;">{html.escape(u.title)}</a>
      </h3>
      <p style="margin:0 0 6px 0;font-size:14px;color:#334155;line-height:1.5;">
        <strong>EN:</strong> {html.escape(u.summary_en)}
      </p>
      <p style="margin:0 0 10px 0;font-size:14px;color:#475569;line-height:1.5;">
        <strong>PT:</strong> {html.escape(u.summary_pt)}
      </p>
      {callout_html}
      <a href="{html.escape(u.url)}" style="color:#059669;font-size:13px;font-weight:600;text-decoration:none;">
        Open Official Source →
      </a>
    </div>
    """


def build_email_message(
    updates: list[VerifiedUpdate],
    schedule: str,
    sender: str,
    recipients: list[str],
    dashboard_url: Optional[str] = None,
) -> EmailMessage:
    date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    scope_label = (
        "Federal" if schedule == "daily" else "State" if schedule == "weekly" else "Brazil"
    )
    high_count = sum(1 for u in updates if u.impact_level == "high")
    high_tag = f" [HIGH IMPACT · {high_count}]" if high_count else ""
    subject = f"[Regulatory Radar]{high_tag} {len(updates)} New {scope_label} iGaming/iLottery Update(s) — {date_str}"

    # Group updates by impact level: high -> medium -> info
    grouped: dict[str, list[VerifiedUpdate]] = {lvl: [] for lvl in IMPACT_ORDER}
    for u in updates:
        grouped.setdefault(u.impact_level if u.impact_level in grouped else "medium", []).append(u)

    plain_lines = [
        f"Brazil iGaming & iLottery Regulatory Radar — {len(updates)} New Verified Update(s)",
        "",
    ]
    sections_html: list[str] = []

    for lvl in IMPACT_ORDER:
        bucket = grouped.get(lvl, [])
        if not bucket:
            continue
        label, fg, bg, _ = IMPACT_META[lvl]
        plain_lines.append(f"=== {label} ({len(bucket)}) ===")
        for u in bucket:
            doc = f" [{u.doc_number}]" if u.doc_number else ""
            plain_lines.extend(
                [
                    f"• {u.jurisdiction} — {u.agency}{doc}",
                    f"  {u.title}",
                    f"  EN: {u.summary_en}",
                    f"  PT: {u.summary_pt}",
                ]
            )
            if u.deadlines_en:
                plain_lines.append(f"  Deadline: {u.deadlines_en}")
            for tk in u.key_takeaways_en[:3]:
                plain_lines.append(f"  - {tk}")
            plain_lines.extend([f"  Source: {u.url}", ""])

        cards = "".join(_render_update_card_html(u) for u in bucket)
        sections_html.append(
            f"""
            <div style="margin-bottom:20px;">
              <h4 style="margin:0 0 10px 0;font-size:12px;letter-spacing:0.06em;color:{fg};text-transform:uppercase;">
                {html.escape(label)} ({len(bucket)})
              </h4>
              {cards}
            </div>
            """
        )

    if dashboard_url:
        plain_lines.append(f"Full Dashboard: {dashboard_url}")

    dashboard_cta = (
        f'<p style="margin-top:18px;"><a href="{html.escape(dashboard_url)}" '
        f'style="display:inline-block;background:#0284c7;color:#ffffff;padding:10px 18px;'
        f'border-radius:8px;text-decoration:none;font-weight:600;font-size:14px;">Open Live Regulatory Dashboard</a></p>'
        if dashboard_url
        else ""
    )

    html_body = f"""<!DOCTYPE html>
<html>
<body style="font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;background:#f0f9ff;padding:24px;color:#0f172a;">
  <div style="max-width:660px;margin:0 auto;">
    <h2 style="margin:0 0 4px 0;font-size:20px;color:#0369a1;">Brazil iGaming &amp; iLottery Regulatory Radar</h2>
    <p style="margin:0 0 20px 0;font-size:13px;color:#64748b;">
      {len(updates)} AI-verified regulatory update(s) detected · {html.escape(scope_label)} Screen ({date_str})
    </p>
    {''.join(sections_html)}
    {dashboard_cta}
    <p style="margin-top:24px;font-size:12px;color:#94a3b8;">
      You received this alert because a genuine new regulatory item passed the 3-layer AI verification gate.
    </p>
  </div>
</body>
</html>"""

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = ", ".join(recipients)
    msg.set_content("\n".join(plain_lines))
    msg.add_alternative(html_body, subtype="html")
    return msg


def send_email_digest(
    updates: list[VerifiedUpdate],
    schedule: str,
) -> tuple[bool, str]:
    """Send an HTML + plain-text email digest; never logs raw email addresses to public logs."""
    if not updates:
        return (False, "No verified updates; skipping email.")

    cfg = _get_smtp_config()
    if not cfg:
        return (
            False,
            "Email alerts skipped: set SMTP_USERNAME, SMTP_PASSWORD, and ALERT_EMAIL_TO to enable.",
        )

    msg = build_email_message(
        updates=updates,
        schedule=schedule,
        sender=cfg["user"],
        recipients=cfg["recipients"],
        dashboard_url=cfg["dashboard_url"],
    )

    try:
        _send_smtp(msg, cfg)
        return (True, f"Email digest sent to {len(cfg['recipients'])} recipient(s) ({len(updates)} update(s)).")
    except Exception as exc:
        return (False, f"Failed to send email digest: {exc}")


def send_health_warning_email(
    record: RunRecord,
    reasons: list[str],
) -> tuple[bool, str]:
    """Send a concise system health warning email when a run fails or stalls across consecutive days."""
    if not reasons:
        return (False, "No health warnings.")

    cfg = _get_smtp_config()
    if not cfg:
        return (False, "Health warning email skipped: SMTP credentials not configured.")

    date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    subject = f"[Regulatory Radar · Health Warning] Action Needed — {date_str}"

    plain_lines = [
        "Brazil iGaming & iLottery Regulatory Radar — System Health Warning",
        f"Run ID: {record.run_id} | Sources OK: {record.sources_ok}/{record.sources_checked} | Failed: {record.sources_failed}",
        "",
        "Detected issue(s):",
        *[f"• {r}" for r in reasons],
    ]
    if cfg["dashboard_url"]:
        plain_lines.extend(["", f"Inspect Monitored Sources & Run Log: {cfg['dashboard_url']}"])

    reasons_html = "".join(f"<li style='margin-bottom:6px;'>{html.escape(r)}</li>" for r in reasons)
    dashboard_btn = (
        f'<p style="margin-top:16px;"><a href="{html.escape(cfg["dashboard_url"])}" '
        f'style="display:inline-block;background:#d97706;color:#ffffff;padding:10px 16px;'
        f'border-radius:8px;text-decoration:none;font-weight:600;font-size:13px;">Inspect Dashboard Health</a></p>'
        if cfg["dashboard_url"]
        else ""
    )

    html_body = f"""<!DOCTYPE html>
<html>
<body style="font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;background:#fffbeb;padding:24px;color:#0f172a;">
  <div style="max-width:600px;margin:0 auto;background:#ffffff;border:1px solid #fde68a;border-left:4px solid #d97706;border-radius:10px;padding:20px;">
    <h2 style="margin:0 0 8px 0;font-size:18px;color:#92400e;">System Health Warning</h2>
    <p style="margin:0 0 12px 0;font-size:13px;color:#64748b;">
      Run <code>{html.escape(record.run_id)}</code> · Sources OK: {record.sources_ok}/{record.sources_checked} · Failed: {record.sources_failed}
    </p>
    <ul style="margin:0 0 12px 18px;padding:0;font-size:14px;color:#334155;">{reasons_html}</ul>
    {dashboard_btn}
  </div>
</body>
</html>"""

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = cfg["user"]
    msg["To"] = ", ".join(cfg["recipients"])
    msg.set_content("\n".join(plain_lines))
    msg.add_alternative(html_body, subtype="html")

    try:
        _send_smtp(msg, cfg)
        return (True, f"Health warning email sent to {len(cfg['recipients'])} recipient(s).")
    except Exception as exc:
        return (False, f"Failed to send health warning email: {exc}")
