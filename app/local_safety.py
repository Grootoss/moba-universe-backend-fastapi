"""Guards so a local copy cannot write to production systems."""

from __future__ import annotations

import os

from sqlalchemy.engine import make_url

LOCAL_HOSTS = {"", "localhost", "127.0.0.1", "::1"}


def _flag(name: str) -> bool:
    return os.getenv(name, "").strip().lower() in {"1", "true", "yes", "on"}


def is_local_host(host: str | None) -> bool:
    return (host or "").strip().strip("[]").lower() in LOCAL_HOSTS


def database_is_local() -> bool:
    from app.config import get_settings

    try:
        return is_local_host(make_url(get_settings().database_url).host)
    except Exception:
        return False


def in_container() -> bool:
    return os.path.exists("/.dockerenv") or bool(os.getenv("KUBERNETES_SERVICE_HOST"))


def ensure_database_target_allowed(database_url: str) -> None:
    """Refuse to run a non-container process against a remote database.

    Production runs in Docker against the host Postgres. Any other process with a
    non-loopback DATABASE_URL is almost certainly a local copy wired to prod.
    """
    host = make_url(database_url).host
    if is_local_host(host) or in_container() or _flag("ALLOW_REMOTE_DB"):
        return
    raise RuntimeError(
        f"Refusing to use non-local database host {host!r}. "
        "A local copy must not touch production: point DATABASE_URL at localhost, "
        "or set ALLOW_REMOTE_DB=1 if this is a production server outside Docker."
    )


def external_services_allowed() -> bool:
    """SMTP/IMAP are off for a local database unless ALLOW_LOCAL_SMTP=1 is set."""
    return not database_is_local() or _flag("ALLOW_LOCAL_SMTP")
