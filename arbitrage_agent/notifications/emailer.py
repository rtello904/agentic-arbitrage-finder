from __future__ import annotations

import smtplib
from dataclasses import asdict
from datetime import date
from email.message import EmailMessage
from pathlib import Path

from arbitrage_agent.config import Settings
from arbitrage_agent.models import RankedOpportunity


class DigestRenderer:
    def __init__(self, template_path: str = "arbitrage_agent/templates/email_digest.txt") -> None:
        self.template = Path(template_path).read_text(encoding="utf-8")

    def render(self, settings: Settings, top_picks: list[RankedOpportunity], watchlist: list[RankedOpportunity]) -> tuple[str, str]:
        subject = f"Arbitrage Digest - {settings.city} - {date.today().isoformat()}"
        top_text = _render_opportunities(top_picks)
        watch_text = _render_opportunities(watchlist) if watchlist else "- No near-threshold candidates today"

        body = self.template
        body = body.replace("{{subject}}", subject)
        body = body.replace("{{city}}", settings.city)
        body = body.replace("{{date}}", date.today().isoformat())
        body = body.replace("{{top_picks}}", top_text)
        body = body.replace("{{watchlist}}", watch_text)
        return subject, body


class EmailNotifier:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def send(self, subject: str, body: str) -> None:
        if not self.settings.email_to:
            raise ValueError("EMAIL_TO is required")

        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = self.settings.email_from
        msg["To"] = self.settings.email_to
        msg.set_content(body)

        if self.settings.email_provider != "smtp":
            raise NotImplementedError("Only smtp email provider is implemented in v1")

        with smtplib.SMTP(self.settings.smtp_host, self.settings.smtp_port, timeout=30) as server:
            server.starttls()
            if self.settings.smtp_user:
                server.login(self.settings.smtp_user, self.settings.smtp_pass)
            server.send_message(msg)


def _render_opportunities(items: list[RankedOpportunity]) -> str:
    if not items:
        return "- None"

    lines: list[str] = []
    for idx, item in enumerate(items, start=1):
        score = asdict(item.score)
        lines.append(
            "\n".join(
                [
                    f"{idx}. {item.listing.title}",
                    f"   Ask: ${item.listing.price:.2f} | Est. Value: ${item.valuation.estimated_market_value:.2f}",
                    f"   Est. Gross Margin: ${item.score.expected_gross_margin:.2f} | Discount: {item.score.discount_pct:.1%}",
                    f"   Confidence: {item.score.confidence:.2f} | Score: {item.score.final_score:.3f}",
                    f"   Why: {', '.join(item.score.reasons) if item.score.reasons else 'Near threshold candidate'}",
                    f"   Risks: {', '.join(item.score.risk_flags) if item.score.risk_flags else 'None flagged'}",
                    f"   Link: {item.listing.url}",
                    f"   JSON: {score}",
                ]
            )
        )
    return "\n\n".join(lines)
