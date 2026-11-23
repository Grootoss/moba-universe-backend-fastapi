"""Outgoing mail. Without SMTP settings the message is kept in memory for local checks."""

from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage

from app.config import get_settings

logger = logging.getLogger(__name__)
outbox: list[dict[str, str]] = []


class MailDeliveryError(RuntimeError):
    pass


def deliver_email(to: str, subject: str, text: str) -> bytes:
    """Send from the site mailbox and return the raw message for the Sent folder."""
    settings = get_settings()
    if not settings.smtp_host:
        raise MailDeliveryError("SMTP is not configured")
    message = EmailMessage()
    message["From"] = settings.smtp_from or "mail@mobauniverse.com"
    message["To"] = to
    message["Subject"] = subject
    message.set_content(text)
    raw = message.as_bytes()
    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20) as smtp:
            if settings.smtp_tls:
                smtp.starttls()
            if settings.smtp_user:
                smtp.login(settings.smtp_user, settings.smtp_password)
            smtp.send_message(message)
    except smtplib.SMTPException as exc:
        raise MailDeliveryError("SMTP rejected the message") from exc
    return raw


def send_email(to: str, subject: str, text: str) -> None:
    try:
        deliver_email(to, subject, text)
    except MailDeliveryError as exc:
        if "not configured" not in str(exc):
            raise
        logger.warning("SMTP is not configured; kept a message for %s", to)
        outbox.append({"to": to, "subject": subject, "text": text})
