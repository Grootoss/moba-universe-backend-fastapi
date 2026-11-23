"""Read the operator mailbox. Credentials stay in the environment, not in the database."""

from __future__ import annotations

import email
import imaplib
from email.header import decode_header, make_header

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from app.config import get_settings
from app.deps import require_admin
from app.models import User

router = APIRouter(prefix="/api/admin/mailbox", tags=["admin-mailbox"])


class MailListItem(BaseModel):
    uid: str
    from_addr: str
    subject: str
    date: str


class MailPage(BaseModel):
    items: list[MailListItem]
    total: int
    page: int
    page_size: int
    configured: bool


class MailMessage(BaseModel):
    uid: str
    from_addr: str
    subject: str
    date: str
    body: str


def _header(value: str | None) -> str:
    if not value:
        return ""
    try:
        return str(make_header(decode_header(value)))
    except Exception:
        return value


def _connect() -> imaplib.IMAP4_SSL:
    settings = get_settings()
    if not settings.imap_host or not settings.imap_password:
        raise HTTPException(status_code=503, detail="Mailbox is not configured")
    client = imaplib.IMAP4_SSL(settings.imap_host, settings.imap_port)
    client.login(settings.imap_user or "mail@mobauniverse.com", settings.imap_password)
    return client


def _body(message: email.message.Message) -> str:
    if message.is_multipart():
        for part in message.walk():
            if part.get_content_type() == "text/plain" and "attachment" not in str(part.get("Content-Disposition")):
                payload = part.get_payload(decode=True) or b""
                charset = part.get_content_charset() or "utf-8"
                return payload.decode(charset, errors="replace")
        return ""
    payload = message.get_payload(decode=True) or b""
    charset = message.get_content_charset() or "utf-8"
    return payload.decode(charset, errors="replace")


@router.get("", response_model=MailPage)
def list_mail(
    _: User = Depends(require_admin),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=50),
):
    settings = get_settings()
    if not settings.imap_host or not settings.imap_password:
        return MailPage(items=[], total=0, page=page, page_size=page_size, configured=False)
    client = _connect()
    try:
        client.select("INBOX", readonly=True)
        status, data = client.search(None, "ALL")
        if status != "OK" or not data or not data[0]:
            return MailPage(items=[], total=0, page=page, page_size=page_size, configured=True)
        uids = list(reversed(data[0].split()))
        total = len(uids)
        chunk = uids[(page - 1) * page_size : page * page_size]
        items: list[MailListItem] = []
        for uid in chunk:
            status, fetched = client.fetch(uid, "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])")
            if status != "OK" or not fetched or not isinstance(fetched[0], tuple):
                continue
            header = email.message_from_bytes(fetched[0][1])
            items.append(
                MailListItem(
                    uid=uid.decode(),
                    from_addr=_header(header.get("From")),
                    subject=_header(header.get("Subject")) or "(без темы)",
                    date=_header(header.get("Date")),
                )
            )
        return MailPage(items=items, total=total, page=page, page_size=page_size, configured=True)
    finally:
        try:
            client.logout()
        except Exception:
            pass


@router.get("/{uid}", response_model=MailMessage)
def read_mail(uid: str, _: User = Depends(require_admin)):
    if not uid.isdigit():
        raise HTTPException(status_code=400, detail="Bad message id")
    client = _connect()
    try:
        client.select("INBOX", readonly=True)
        status, fetched = client.fetch(uid.encode(), "(BODY.PEEK[])")
        if status != "OK" or not fetched or not isinstance(fetched[0], tuple):
            raise HTTPException(status_code=404, detail="Message not found")
        message = email.message_from_bytes(fetched[0][1])
        return MailMessage(
            uid=uid,
            from_addr=_header(message.get("From")),
            subject=_header(message.get("Subject")) or "(без темы)",
            date=_header(message.get("Date")),
            body=_body(message)[:20000],
        )
    finally:
        try:
            client.logout()
        except Exception:
            pass
