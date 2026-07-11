"""
Notification channels behind a common interface, same pattern as
`AIProvider`/`EmbeddingProvider`. Each channel is independently optional —
missing config for one channel logs and no-ops rather than raising, so a
site that's only configured Telegram doesn't get WhatsApp errors on every
alarm.
"""
import asyncio
import logging
import smtplib
from abc import ABC, abstractmethod
from email.mime.text import MIMEText

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)


class NotificationChannel(ABC):
    @abstractmethod
    async def send(self, target: str, subject: str, body: str) -> bool:
        """Returns True if the send succeeded, False otherwise. Never raises."""
        ...


class EmailChannel(NotificationChannel):
    async def send(self, target: str, subject: str, body: str) -> bool:
        if not settings.SMTP_HOST:
            logger.info("Email channel not configured (SMTP_HOST unset) — skipping send to %s", target)
            return False
        return await asyncio.get_running_loop().run_in_executor(None, self._send_sync, target, subject, body)

    def _send_sync(self, target: str, subject: str, body: str) -> bool:
        try:
            msg = MIMEText(body)
            msg["Subject"] = subject
            msg["From"] = settings.SMTP_FROM
            msg["To"] = target
            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
                server.starttls()
                if settings.SMTP_USER:
                    server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                server.sendmail(settings.SMTP_FROM, [target], msg.as_string())
            return True
        except Exception:
            logger.exception("Failed to send email to %s", target)
            return False


class WhatsAppChannel(NotificationChannel):
    """Uses the Meta WhatsApp Cloud API. `target` is an E.164 phone number."""

    async def send(self, target: str, subject: str, body: str) -> bool:
        if not settings.WHATSAPP_API_TOKEN or not settings.WHATSAPP_PHONE_NUMBER_ID:
            logger.info("WhatsApp channel not configured — skipping send to %s", target)
            return False
        url = f"https://graph.facebook.com/v19.0/{settings.WHATSAPP_PHONE_NUMBER_ID}/messages"
        payload = {
            "messaging_product": "whatsapp",
            "to": target,
            "type": "text",
            "text": {"body": f"{subject}\n\n{body}"},
        }
        headers = {"Authorization": f"Bearer {settings.WHATSAPP_API_TOKEN}"}
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.post(url, json=payload, headers=headers)
                resp.raise_for_status()
            return True
        except Exception:
            logger.exception("Failed to send WhatsApp message to %s", target)
            return False


class TelegramChannel(NotificationChannel):
    """`target` is the recipient's Telegram chat ID (see docs/INSTALL.md for how users find theirs)."""

    async def send(self, target: str, subject: str, body: str) -> bool:
        if not settings.TELEGRAM_BOT_TOKEN:
            logger.info("Telegram channel not configured — skipping send to %s", target)
            return False
        url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
        payload = {"chat_id": target, "text": f"*{subject}*\n\n{body}", "parse_mode": "Markdown"}
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.post(url, json=payload)
                resp.raise_for_status()
            return True
        except Exception:
            logger.exception("Failed to send Telegram message to %s", target)
            return False


class PushChannel(NotificationChannel):
    """
    Placeholder: mobile push requires a provider (FCM for Android/web,
    APNs for iOS) and a device-token registration flow that doesn't exist
    yet. This intentionally no-ops with a clear log line rather than
    pretending to send, so nobody debugs a "missing" push notification that
    was never actually implemented.
    """

    async def send(self, target: str, subject: str, body: str) -> bool:
        logger.info("Push notifications are not yet implemented (target=%s) — see docs/ADMIN_GUIDE.md", target)
        return False


def get_channel(name: str) -> NotificationChannel:
    return {
        "email": EmailChannel(),
        "whatsapp": WhatsAppChannel(),
        "telegram": TelegramChannel(),
        "push": PushChannel(),
    }[name]
