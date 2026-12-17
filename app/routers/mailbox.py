"""One mailbox, mail@mobauniverse.com: read inbox and sent mail, send replies."""

from __future__ import annotations

import email
import imaplib
import re
import time
from email.header import decode_header, make_header
from html.parser import HTMLParser

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, EmailStr, Field, field_validator

from app.config import get_settings
from app.deps import require_admin
from app.local_safety import external_services_allowed
from app.mailer import MailDeliveryError, deliver_email
from app.models import User

router = APIRouter(prefix="/api/admin/mailbox", tags=["admin-mailbox"])

_SENT_FALLBACKS = ("Sent", "INBOX.Sent", "Sent Items", "INBOX.Sent Items")


class MailListItem(BaseModel):
    uid: str
    from_addr: str
    to_addr: str
    subject: str
    date: str


class MailPage(BaseModel):
    items: list[MailListItem]
    total: int
    page: int
    page_size: int
    configured: bool
    folder: str
    notice: str = ""


class MailMessage(BaseModel):
    uid: str
    from_addr: str
    to_addr: str
    subject: str
    date: str
    body: str


class MailSendIn(BaseModel):
    to: EmailStr
    subject: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=20000)

    @field_validator("subject")
    @classmethod
    def one_line(cls, value: str) -> str:
        clean = " ".join(value.split())
        if not clean:
            raise ValueError("Subject is required")
        return clean

    @field_validator("body")
    @classmethod
    def body_text(cls, value: str) -> str:
        clean = value.replace("\r\n", "\n").strip()
        if not clean:
            raise ValueError("Message is empty")
        return clean


class MailSendOut(BaseModel):
    detail: str
    saved: bool


class _HTMLText(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.skip = 0

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag in {"script", "style"}:
            self.skip += 1
        if tag in {"p", "br", "div", "li", "tr", "h1", "h2", "h3"}:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style"} and self.skip:
            self.skip -= 1

    def handle_data(self, data: str) -> None:
        if not self.skip:
            self.parts.append(data)


def _header(value: str | None) -> str:
    if not value:
        return ""
    try:
        return str(make_header(decode_header(value)))
    except Exception:
        return value


def _html_to_text(raw: str) -> str:
    parser = _HTMLText()
    parser.feed(raw)
    text = "".join(parser.parts)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def _part_text(part: email.message.Message) -> str:
    payload = part.get_payload(decode=True) or b""
    charset = part.get_content_charset() or "utf-8"
    raw = payload.decode(charset, errors="replace")
    if part.get_content_type() == "text/html":
        return _html_to_text(raw)
    return raw.strip()


def _body(message: email.message.Message) -> str:
    plain = ""
    html = ""
    if message.is_multipart():
        for part in message.walk():
            disposition = str(part.get("Content-Disposition") or "")
            if "attachment" in disposition.lower():
                continue
            kind = part.get_content_type()
            if kind == "text/plain" and not plain:
                plain = _part_text(part)
            elif kind == "text/html" and not html:
                html = _part_text(part)
    else:
        kind = message.get_content_type()
        text = _part_text(message)
        plain = text if kind != "text/html" else ""
        html = text if kind == "text/html" else ""
    return (plain or html)[:20000]


def _connect() -> imaplib.IMAP4_SSL:
    settings = get_settings()
    if not settings.imap_host or not settings.imap_password or not external_services_allowed():
        raise HTTPException(status_code=503, detail="Mailbox is not configured")
    client = imaplib.IMAP4_SSL(settings.imap_host, settings.imap_port)
    try:
        client.login(settings.imap_user or "mail@mobauniverse.com", settings.imap_password)
    except imaplib.IMAP4.error as exc:
        raise HTTPException(status_code=503, detail="Mailbox login failed") from exc
    return client


def _logout(client: imaplib.IMAP4_SSL) -> None:
    try:
        client.logout()
    except Exception:
        pass


def _folder(value: str) -> str:
    if value in {"inbox", "sent"}:
        return value
    raise HTTPException(status_code=400, detail="Unknown folder")


def _sent_name(client: imaplib.IMAP4_SSL) -> str | None:
    status, boxes = client.list()
    if status == "OK" and boxes:
        for box in boxes:
            if not isinstance(box, bytes):
                continue
            text = box.decode("utf-8", errors="replace")
            if "\\sent" not in text.lower():
                continue
            match = re.search(r'"([^"]+)"\s*$', text)
            if match:
                return match.group(1)
    for candidate in _SENT_FALLBACKS:
        status, _ = client.select(candidate, readonly=True)
        if status == "OK":
            return candidate
    return None


def _select(client: imaplib.IMAP4_SSL, folder: str) -> str:
    if folder == "inbox":
        status, _ = client.select("INBOX", readonly=True)
        if status != "OK":
            raise HTTPException(status_code=503, detail="Inbox is not available")
        return ""
    name = _sent_name(client)
    if not name:
        return "Sent folder was not found"
    status, _ = client.select(name, readonly=True)
    if status != "OK":
        return "Sent folder was not found"
    return ""


def _message_out(uid: str, message: email.message.Message) -> MailMessage:
    return MailMessage(
        uid=uid,
        from_addr=_header(message.get("From")),
        to_addr=_header(message.get("To")),
        subject=_header(message.get("Subject")) or "(без темы)",
        date=_header(message.get("Date")),
        body=_body(message),
    )


@router.get("", response_model=MailPage)
def list_mail(
    _: User = Depends(require_admin),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=50),
    folder: str = Query("inbox"),
):
    folder = _folder(folder)
    settings = get_settings()
    if not settings.imap_host or not settings.imap_password or not external_services_allowed():
        return MailPage(items=[], total=0, page=page, page_size=page_size, configured=False, folder=folder)
    client = _connect()
    try:
        notice = _select(client, folder)
        if notice:
            return MailPage(
                items=[],
                total=0,
                page=page,
                page_size=page_size,
                configured=True,
                folder=folder,
                notice=notice,
            )
        status, data = client.search(None, "ALL")
        if status != "OK" or not data or not data[0]:
            return MailPage(items=[], total=0, page=page, page_size=page_size, configured=True, folder=folder)
        uids = list(reversed(data[0].split()))
        total = len(uids)
        chunk = uids[(page - 1) * page_size : page * page_size]
        items: list[MailListItem] = []
        for uid in chunk:
            status, fetched = client.fetch(uid, "(BODY.PEEK[HEADER.FIELDS (FROM TO SUBJECT DATE)])")
            if status != "OK" or not fetched or not isinstance(fetched[0], tuple):
                continue
            header = email.message_from_bytes(fetched[0][1])
            items.append(
                MailListItem(
                    uid=uid.decode(),
                    from_addr=_header(header.get("From")),
                    to_addr=_header(header.get("To")),
                    subject=_header(header.get("Subject")) or "(без темы)",
                    date=_header(header.get("Date")),
                )
            )
        return MailPage(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            configured=True,
            folder=folder,
        )
    finally:
        _logout(client)


@router.post("/send", response_model=MailSendOut)
def send_mail(body: MailSendIn, _: User = Depends(require_admin)):
    try:
        raw = deliver_email(str(body.to), body.subject, body.body)
    except MailDeliveryError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    saved = _save_sent(raw)
    return MailSendOut(detail="Sent", saved=saved)


@router.get("/{uid}", response_model=MailMessage)
def read_mail(
    uid: str,
    _: User = Depends(require_admin),
    folder: str = Query("inbox"),
):
    folder = _folder(folder)
    if not uid.isdigit():
        raise HTTPException(status_code=400, detail="Bad message id")
    client = _connect()
    try:
        notice = _select(client, folder)
        if notice:
            raise HTTPException(status_code=404, detail=notice)
        status, fetched = client.fetch(uid.encode(), "(BODY.PEEK[])")
        if status != "OK" or not fetched or not isinstance(fetched[0], tuple):
            raise HTTPException(status_code=404, detail="Message not found")
        message = email.message_from_bytes(fetched[0][1])
        return _message_out(uid, message)
    finally:
        _logout(client)


def _save_sent(raw: bytes) -> bool:
    settings = get_settings()
    if not settings.imap_host or not settings.imap_password or not external_services_allowed():
        return False
    try:
        client = _connect()
    except HTTPException:
        return False
    try:
        name = _sent_name(client)
        if not name:
            return False
        status = client.append(name, "\\Seen", imaplib.Time2Internaldate(time.time()), raw)
        return status[0] == "OK"
    except Exception:
        return False
    finally:
        _logout(client)
