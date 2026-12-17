"""Outgoing mail. Without SMTP settings the message is kept in memory for local checks."""

from __future__ import annotations

import logging
import smtplib
import socket
import ssl
from email.message import EmailMessage

from app.config import get_settings
from app.local_safety import external_services_allowed

logger = logging.getLogger(__name__)
outbox: list[dict[str, str]] = []
SMTP_TIMEOUT = 8


class MailDeliveryError(RuntimeError):
    pass


class _SMTP4(smtplib.SMTP):
    """Connect by IPv4, but keep the hostname for the TLS certificate."""

    def _get_socket(self, host, port, timeout):
        records = socket.getaddrinfo(host, port, socket.AF_INET, socket.SOCK_STREAM)
        if not records:
            raise OSError(f"no IPv4 address for {host}")
        return socket.create_connection(records[0][4], timeout)


class _SMTP4SSL(smtplib.SMTP_SSL):
    def _get_socket(self, host, port, timeout):
        records = socket.getaddrinfo(host, port, socket.AF_INET, socket.SOCK_STREAM)
        if not records:
            raise OSError(f"no IPv4 address for {host}")
        raw = socket.create_connection(records[0][4], timeout)
        context = ssl.create_default_context()
        return context.wrap_socket(raw, server_hostname=host)


def _reason(exc: BaseException) -> str:
    text = " ".join(str(exc).split())
    return text[:300] if text else exc.__class__.__name__


def _send_via(host: str, port: int, user: str, password: str, message: EmailMessage, mode: str) -> None:
    client_cls = _SMTP4SSL if mode == "ssl" else _SMTP4
    with client_cls(host, port, timeout=SMTP_TIMEOUT) as smtp:
        smtp.ehlo()
        if mode == "starttls":
            smtp.starttls(context=ssl.create_default_context())
            smtp.ehlo()
        if user:
            smtp.login(user, password)
        smtp.send_message(message)


def deliver_email(to: str, subject: str, text: str) -> bytes:
    """Send from the site mailbox and return the raw message for the Sent folder."""
    settings = get_settings()
    if not settings.smtp_host:
        raise MailDeliveryError("SMTP is not configured")
    if not external_services_allowed():
        raise MailDeliveryError("SMTP is not configured for a local database (ALLOW_LOCAL_SMTP=1 to override)")
    message = EmailMessage()
    message["From"] = settings.smtp_from or "mail@mobauniverse.com"
    message["To"] = to
    message["Subject"] = subject
    message.set_content(text)
    raw = message.as_bytes()
    # Timeweb accepts STARTTLS on 587 and SSL on 465. If 587 does not connect, try 465.
    attempts: list[tuple[str, int]] = []
    if settings.smtp_port == 465:
        attempts.append(("ssl", 465))
    else:
        attempts.append(("starttls" if settings.smtp_tls else "plain", settings.smtp_port))
        if settings.smtp_tls and settings.smtp_port != 465:
            attempts.append(("ssl", 465))
    last: BaseException | None = None
    for mode, port in attempts:
        try:
            _send_via(settings.smtp_host, port, settings.smtp_user, settings.smtp_password, message, mode)
            return raw
        except smtplib.SMTPAuthenticationError as exc:
            logger.warning(
                "SMTP login failed user=%s host=%s password_length=%s",
                settings.smtp_user,
                settings.smtp_host,
                len(settings.smtp_password),
            )
            raise MailDeliveryError(f"SMTP rejected the login: {_reason(exc)}") from exc
        except (smtplib.SMTPSenderRefused, smtplib.SMTPRecipientsRefused, smtplib.SMTPDataError) as exc:
            raise MailDeliveryError(f"SMTP rejected the message: {_reason(exc)}") from exc
        except (smtplib.SMTPException, OSError, TimeoutError) as exc:
            last = exc
            logger.warning("SMTP %s:%s %s failed: %s", settings.smtp_host, port, mode, _reason(exc))
    raise MailDeliveryError(f"SMTP rejected the message: {_reason(last) if last else 'no response'}")


def send_email(to: str, subject: str, text: str) -> None:
    try:
        deliver_email(to, subject, text)
    except MailDeliveryError as exc:
        if "not configured" not in str(exc):
            raise
        logger.warning("SMTP is not configured; kept a message for %s", to)
        outbox.append({"to": to, "subject": subject, "text": text})
