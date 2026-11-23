"""Outgoing mail. Without SMTP settings the message is kept in memory for local checks."""

from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage

from app.config import get_settings

logger = logging.getLogger(__name__)
outbox: list[dict[str, str]] = []


def send_email(to: str, subject: str, text: str) -> None:
    settings = get_settings()
    if not settings.smtp_host:
        logger.warning("SMTP is not configured; kept a message for %s", to)
        outbox.append({"to": to, "subject": subject, "text": text})
        return
    message = EmailMessage()
    message["From"] = settings.smtp_from or "mail@mobauniverse.com"
    message["To"] = to
    message["Subject"] = subject
    message.set_content(text)
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20) as smtp:
        if settings.smtp_tls:
            smtp.starttls()
        if settings.smtp_user:
            smtp.login(settings.smtp_user, settings.smtp_password)
        smtp.send_message(message)
