"""Notification integrations: SMTP email, Slack webhook, Discord webhook.

Used by app.monitoring.alerts. All optional; when unconfigured, send_* returns
a structured 'skipped_unconfigured' result rather than raising, so alerting
falls back to in-dashboard notifications only.
"""

from __future__ import annotations

import logging
import smtplib
from dataclasses import dataclass
from email.mime.text import MIMEText

import httpx

from app.integrations.base import Integration, register_integration

logger = logging.getLogger(__name__)


@dataclass
class SendResult:
    status: str  # "sent" | "failed" | "skipped_unconfigured"
    detail: str = ""


@register_integration
class SMTPEmail(Integration):
    key = "smtp"
    name = "Email (SMTP)"
    category = "notifications"

    def is_configured(self) -> bool:
        return bool(self.settings.smtp_host and self.settings.smtp_from_address)

    def send(self, to: list[str], subject: str, body: str) -> SendResult:
        if not self.is_configured() or not to:
            return SendResult("skipped_unconfigured", "SMTP not configured or no recipients")
        msg = MIMEText(body, "html")
        msg["Subject"] = subject
        msg["From"] = self.settings.smtp_from_address
        msg["To"] = ", ".join(to)
        try:
            with smtplib.SMTP(self.settings.smtp_host, self.settings.smtp_port, timeout=20) as server:
                server.starttls()
                if self.settings.smtp_username:
                    server.login(self.settings.smtp_username, self.settings.smtp_password or "")
                server.sendmail(self.settings.smtp_from_address, to, msg.as_string())
            return SendResult("sent", f"Sent to {len(to)} recipient(s)")
        except Exception as exc:
            logger.warning("SMTP send failed: %s", exc)
            return SendResult("failed", str(exc))


@register_integration
class SlackWebhook(Integration):
    key = "slack"
    name = "Slack"
    category = "notifications"

    def _webhook(self) -> str | None:
        return getattr(self.settings, "slack_webhook_url", None) or None

    def is_configured(self) -> bool:
        return bool(self._webhook())

    def send(self, text: str) -> SendResult:
        url = self._webhook()
        if not url:
            return SendResult("skipped_unconfigured", "Slack webhook not configured")
        try:
            httpx.post(url, json={"text": text}, timeout=15.0).raise_for_status()
            return SendResult("sent")
        except Exception as exc:
            logger.warning("Slack send failed: %s", exc)
            return SendResult("failed", str(exc))


@register_integration
class DiscordWebhook(Integration):
    key = "discord"
    name = "Discord"
    category = "notifications"

    def _webhook(self) -> str | None:
        return getattr(self.settings, "discord_webhook_url", None) or None

    def is_configured(self) -> bool:
        return bool(self._webhook())

    def send(self, content: str) -> SendResult:
        url = self._webhook()
        if not url:
            return SendResult("skipped_unconfigured", "Discord webhook not configured")
        try:
            httpx.post(url, json={"content": content[:1900]}, timeout=15.0).raise_for_status()
            return SendResult("sent")
        except Exception as exc:
            logger.warning("Discord send failed: %s", exc)
            return SendResult("failed", str(exc))
