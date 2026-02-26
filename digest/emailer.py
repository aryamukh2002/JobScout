"""
Builds and sends the daily email digest.
"""
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime
from typing import List
from models.database import Job


def send_digest(jobs: List[Job]) -> None:
    """Send the daily digest email with new relevant jobs."""
    if not jobs:
        print("[Digest] No new relevant jobs to send today.")
        return

    html = _build_html(jobs)
    plain = _build_plain(jobs)
    _send_email(html, plain, len(jobs))


# ── Email builders ────────────────────────────────────────────────────────────

def _build_html(jobs: List[Job]) -> str:
    date_str = datetime.now().strftime("%A, %B %d %Y")
    rows = ""
    for job in sorted(jobs, key=lambda j: j.relevance, reverse=True):
        relevance_pct = int(job.relevance * 100)
        rows += f"""
        <div style="border:1px solid #e5e7eb;border-radius:8px;padding:20px;margin-bottom:16px;">
          <div style="display:flex;justify-content:space-between;align-items:center;">
            <div>
              <span style="font-size:18px;font-weight:600;color:#111;">{job.title}</span>
              <span style="margin-left:8px;color:#6b7280;">@ {job.company}</span>
            </div>
            <span style="background:#dcfce7;color:#15803d;padding:4px 10px;border-radius:999px;font-size:13px;">
              {relevance_pct}% match
            </span>
          </div>
          <p style="color:#374151;margin:12px 0;line-height:1.6;">{job.brief}</p>
          <a href="{job.url}" style="background:#2563eb;color:#fff;padding:8px 18px;
             border-radius:6px;text-decoration:none;font-size:14px;">Apply →</a>
        </div>"""

    return f"""
    <html><body style="font-family:system-ui,sans-serif;max-width:700px;margin:auto;padding:24px;">
      <h1 style="color:#111;">🧳 Your Job Digest — {date_str}</h1>
      <p style="color:#6b7280;">{len(jobs)} new relevant postings found today</p>
      {rows}
      <p style="color:#9ca3af;font-size:12px;margin-top:32px;">
        Powered by JobScout · Unsubscribe anytime
      </p>
    </body></html>"""


def _build_plain(jobs: List[Job]) -> str:
    lines = [f"Your Job Digest — {datetime.now().strftime('%B %d %Y')}", "=" * 50, ""]
    for job in sorted(jobs, key=lambda j: j.relevance, reverse=True):
        lines += [
            f"{job.title} @ {job.company} ({int(job.relevance*100)}% match)",
            f"Link: {job.url}",
            f"Brief: {job.brief}",
            "-" * 40,
            "",
        ]
    return "\n".join(lines)


# ── Sender ────────────────────────────────────────────────────────────────────

def _send_email(html: str, plain: str, count: int) -> None:
    host      = os.getenv("SMTP_HOST", "smtp.gmail.com")
    port      = int(os.getenv("SMTP_PORT", 587))
    user      = os.getenv("SMTP_USER")
    password  = os.getenv("SMTP_PASS")
    recipient = os.getenv("DIGEST_RECIPIENT", user)

    if not user or not password:
        print("[Digest] SMTP credentials not set — printing digest to console instead.\n")
        print(plain)
        return

    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"🧳 {count} New Jobs — {datetime.now().strftime('%b %d')}"
    msg["From"]    = user
    msg["To"]      = recipient
    msg.attach(MIMEText(plain, "plain"))
    msg.attach(MIMEText(html, "html"))

    with smtplib.SMTP(host, port) as server:
        server.starttls()
        server.login(user, password)
        server.sendmail(user, recipient, msg.as_string())

    print(f"[Digest] ✅ Sent digest with {count} jobs to {recipient}")
