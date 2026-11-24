"""Outgoing mail. Without SMTP settings the message is kept in memory for local checks."""

from __future__ import annotations

import logging
import smtplib
import socket
from email.message import EmailMessage

from app.config import get_settings

logger = logging.getLogger(__name__)
outbox: list[dict[str, str]] = []
SMTP_TIMEOUT = 8


class MailDeliveryError(RuntimeError):
    pass


def _connect_ipv4(host: str, port: int) -> smtplib.SMTP:
    records = socket.getaddrinfo(host, port, socket.AF_INET, socket.SOCK_STREAM)
    if not records:
        raise MailDeliveryError("SMTP host is not reachable")
    ip = records[0][4][0]
    smtp = smtplib.SMTP(timeout=SMTP_TIMEOUT)
    smtp.connect(ip, port)
    smtp._host = host
    return smtp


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
        with _connect_ipv4(settings.smtp_host, settings.smtp_port) as smtp:
            smtp.ehlo()
            if settings.smtp_tls:
                smtp.starttls()
                smtp.ehlo()
            if settings.smtp_user:
                smtp.login(settings.smtp_user, settings.smtp_password)
            smtp.send_message(message)
    except (smtplib.SMTPException, OSError, TimeoutError) as exc:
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
