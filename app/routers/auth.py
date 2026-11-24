"""Registration, sign-in, email confirmation, and password reset."""

import hashlib
import logging
import secrets
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from jwt.exceptions import InvalidTokenError
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.client_ip import client_ip
from app.config import get_settings
from app.database import get_db
from app.deps import get_current_user, require_admin
from app.mailer import MailDeliveryError, send_email
from app.models import EmailToken, ModerationStatus, User, UserProfile, UserRole
from app.rate_limit import (
    assert_login_allowed,
    clear_login_failures,
    record_login_failure,
    reserve_registration_slot,
)
from app.schemas import (
    EmailTokenIn,
    ForgotPasswordIn,
    LoginIn,
    MessageOut,
    PasswordResetIn,
    RefreshIn,
    RegisterIn,
    TokenOut,
    UserOut,
)
from app.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    dummy_password_hash,
    hash_password,
    token_version_matches,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])
logger = logging.getLogger(__name__)


def _tokens_for(user: User) -> TokenOut:
    return TokenOut(
        access_token=create_access_token(user.id, user.role, user.token_version or 0),
        refresh_token=create_refresh_token(user.id, user.role, user.token_version or 0),
    )


def _hash_token(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


def _issue_token(db: Session, user: User, purpose: str, hours: int) -> str:
    raw = secrets.token_urlsafe(32)
    now = datetime.now(UTC)
    for old in db.scalars(
        select(EmailToken).where(
            EmailToken.user_id == user.id,
            EmailToken.purpose == purpose,
            EmailToken.used_at.is_(None),
        )
    ).all():
        old.used_at = now
    db.add(
        EmailToken(
            user_id=user.id,
            purpose=purpose,
            token_hash=_hash_token(raw),
            expires_at=now + timedelta(hours=hours),
        )
    )
    return raw


def _take_token(db: Session, raw: str, purpose: str) -> EmailToken:
    row = db.scalar(select(EmailToken).where(EmailToken.token_hash == _hash_token(raw.strip())))
    now = datetime.now(UTC)
    expires = None if row is None else row.expires_at
    if expires is not None and expires.tzinfo is None:
        expires = expires.replace(tzinfo=UTC)
    if row is None or row.purpose != purpose or row.used_at is not None or expires is None or expires < now:
        raise HTTPException(status_code=400, detail="This link is invalid or expired")
    row.used_at = now
    return row


def _mail_link(lang: str, path: str, token: str) -> str:
    base = get_settings().site_url.rstrip("/")
    language = "en" if lang == "en" else "ru"
    return f"{base}/{language}/{path}?token={token}"


def _send_verify(user: User, token: str, lang: str) -> None:
    link = _mail_link(lang, "verify-email", token)
    if lang == "en":
        subject = "Confirm your email — Moba Universe"
        text = (
            "Confirm your email to finish registration at Moba Universe.\n\n"
            f"{link}\n\n"
            "The link works for 24 hours. If you did not register, ignore this message."
        )
    else:
        subject = "Подтвердите почту — Moba Universe"
        text = (
            "Подтвердите почту, чтобы закончить регистрацию на Moba Universe.\n\n"
            f"{link}\n\n"
            "Ссылка действует 24 часа. Если вы не регистрировались, просто удалите письмо."
        )
    send_email(user.email, subject, text)


def _send_reset(user: User, token: str, lang: str) -> None:
    link = _mail_link(lang, "reset-password", token)
    if lang == "en":
        subject = "Reset your password — Moba Universe"
        text = (
            "A password reset was requested for this email.\n\n"
            f"{link}\n\n"
            "The link works for 2 hours. If you did not ask for it, ignore this message."
        )
    else:
        subject = "Сброс пароля — Moba Universe"
        text = (
            "Для этой почты запросили смену пароля.\n\n"
            f"{link}\n\n"
            "Ссылка действует 2 часа. Если это были не вы, просто удалите письмо."
        )
    send_email(user.email, subject, text)


def _deliver(action) -> None:
    try:
        action()
    except Exception as exc:
        logger.exception("outbound mail failed")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Confirmation email could not be sent",
        ) from exc


@router.post("/register", response_model=MessageOut, status_code=status.HTTP_201_CREATED)
def register(body: RegisterIn, request: Request, db: Session = Depends(get_db)):
    email = body.email.lower()
    existing = db.scalar(select(User).where(User.email == email))
    if existing:
        if existing.email_verified or not verify_password(body.password, existing.password_hash):
            raise HTTPException(status_code=400, detail="Email already registered")
        token = _issue_token(db, existing, "verify", 24)
        db.commit()
        _deliver(lambda: _send_verify(existing, token, body.lang))
        return MessageOut(detail="Confirmation email sent")
    if db.scalar(select(User).where(func.lower(User.username) == body.username.lower())):
        raise HTTPException(status_code=400, detail="Username already taken")

    ip = client_ip(request)
    reserve_registration_slot(db, ip)
    user = User(
        email=email,
        username=body.username,
        password_hash=hash_password(body.password),
        role=UserRole.user.value,
        registration_ip=ip,
        email_verified=False,
        profile_edit_unlocked=True,
    )
    db.add(user)
    db.flush()
    db.add(
        UserProfile(
            user_id=user.id,
            nickname=body.username,
            bio="",
            moderation_status=ModerationStatus.draft.value,
            moderation_note="",
            is_public=False,
        )
    )
    token = _issue_token(db, user, "verify", 24)
    db.commit()
    _deliver(lambda: _send_verify(user, token, body.lang))
    return MessageOut(detail="Confirmation email sent")


@router.post("/verify-email", response_model=MessageOut)
def verify_email(body: EmailTokenIn, db: Session = Depends(get_db)):
    row = _take_token(db, body.token, "verify")
    user = db.get(User, row.user_id)
    if user is None:
        raise HTTPException(status_code=400, detail="This link is invalid or expired")
    user.email_verified = True
    db.commit()
    return MessageOut(detail="Email confirmed")


@router.post("/resend-verification", response_model=MessageOut)
def resend_verification(body: ForgotPasswordIn, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == str(body.email).lower()))
    if user and not user.email_verified:
        token = _issue_token(db, user, "verify", 24)
        db.commit()
        try:
            _send_verify(user, token, body.lang)
        except (MailDeliveryError, OSError, TimeoutError):
            logger.exception("verification mail failed")
    return MessageOut(detail="If the account exists and is not confirmed, a new letter was sent")


@router.post("/forgot-password", response_model=MessageOut)
def forgot_password(body: ForgotPasswordIn, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == str(body.email).lower()))
    if user and user.email_verified:
        token = _issue_token(db, user, "reset", 2)
        db.commit()
        try:
            _send_reset(user, token, body.lang)
        except (MailDeliveryError, OSError, TimeoutError):
            logger.exception("password reset mail failed")
    elif user and not user.email_verified:
        token = _issue_token(db, user, "verify", 24)
        db.commit()
        try:
            _send_verify(user, token, body.lang)
        except (MailDeliveryError, OSError, TimeoutError):
            logger.exception("verification mail failed")
    return MessageOut(detail="If the account exists, a letter was sent")


@router.post("/reset-password", response_model=MessageOut)
def reset_password(body: PasswordResetIn, db: Session = Depends(get_db)):
    row = _take_token(db, body.token, "reset")
    user = db.get(User, row.user_id)
    if user is None:
        raise HTTPException(status_code=400, detail="This link is invalid or expired")
    user.password_hash = hash_password(body.password)
    user.token_version = (user.token_version or 0) + 1
    user.email_verified = True
    db.commit()
    return MessageOut(detail="Password updated")


@router.post("/login", response_model=TokenOut)
def login(body: LoginIn, request: Request, db: Session = Depends(get_db)):
    email = body.email.lower()
    ip = client_ip(request)
    assert_login_allowed(db, ip, email)
    user = db.scalar(select(User).where(User.email == email))
    password_ok = (
        verify_password(body.password, user.password_hash)
        if user
        else verify_password(body.password, dummy_password_hash())
    )
    if not user or not password_ok:
        record_login_failure(db, ip, email)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    if not user.email_verified:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Email is not confirmed")
    clear_login_failures(db, email)
    return _tokens_for(user)


@router.post("/refresh", response_model=TokenOut)
def refresh(body: RefreshIn, db: Session = Depends(get_db)):
    try:
        payload = decode_token(body.refresh_token)
        if payload.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Refresh token required")
        user_id = int(payload["sub"])
    except HTTPException:
        raise
    except (InvalidTokenError, KeyError, ValueError, TypeError):
        raise HTTPException(status_code=401, detail="Invalid refresh token") from None

    user = db.get(User, user_id)
    if not user or not token_version_matches(payload, user.token_version or 0):
        raise HTTPException(status_code=401, detail="Invalid refresh token")
    return _tokens_for(user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    user.token_version = (user.token_version or 0) + 1
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user


@router.get("/admin-check")
def admin_check(_: User = Depends(require_admin)):
    return {"ok": True}
