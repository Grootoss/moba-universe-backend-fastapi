"""Shared fixtures: one PostgreSQL schema for the run, empty tables per test."""

from __future__ import annotations

import os
from functools import lru_cache

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import sessionmaker

from app.config import get_settings
from app.database import Base, get_db
from app.models import (
    Article,
    ArticleStatus,
    ArticleTranslation,
    Category,
    User,
    UserRole,
)
from app.security import hash_password
from main import app

get_settings.cache_clear()

TEST_SCHEMA = "pytest"


def _test_database_url() -> str:
    """Prefer TEST_DATABASE_URL, else the same Postgres as the app (DATABASE_URL)."""
    return (
        os.getenv("TEST_DATABASE_URL")
        or os.getenv("DATABASE_URL_TEST")
        or get_settings().database_url
    )


@lru_cache
def cached_password_hash(password: str) -> str:
    """Fixture users share a hash. Registration still hashes inside the API."""
    return hash_password(password)


def make_user(
    db_session,
    *,
    email: str,
    username: str,
    password: str = "secret12",
    role: str = UserRole.user.value,
) -> User:
    user = User(
        email=email,
        username=username,
        password_hash=cached_password_hash(password),
        role=role,
        profile_edit_unlocked=True,
        email_verified=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture(scope="session")
def _engine():
    url = _test_database_url()
    if not url.startswith("postgresql"):
        raise RuntimeError(
            "Tests require PostgreSQL. Set TEST_DATABASE_URL or DATABASE_URL "
            "to a postgresql+psycopg://... connection string."
        )

    engine = create_engine(url, pool_pre_ping=True)

    @event.listens_for(engine, "connect")
    def set_search_path(dbapi_connection, _connection_record):  # noqa: ARG001
        cursor = dbapi_connection.cursor()
        cursor.execute(f'SET search_path TO "{TEST_SCHEMA}"')
        cursor.close()

    with engine.begin() as conn:
        conn.execute(text(f'DROP SCHEMA IF EXISTS "{TEST_SCHEMA}" CASCADE'))
        conn.execute(text(f'CREATE SCHEMA "{TEST_SCHEMA}"'))
        conn.execute(text(f'SET search_path TO "{TEST_SCHEMA}"'))
    Base.metadata.create_all(bind=engine)
    yield engine
    with engine.begin() as conn:
        conn.execute(text(f'DROP SCHEMA IF EXISTS "{TEST_SCHEMA}" CASCADE'))
    engine.dispose()


def _truncate(engine) -> None:
    names = ", ".join(f'"{table.name}"' for table in Base.metadata.sorted_tables)
    with engine.begin() as conn:
        conn.execute(text(f"TRUNCATE {names} RESTART IDENTITY CASCADE"))


@pytest.fixture()
def db_session(_engine):
    _truncate(_engine)
    session = sessionmaker(bind=_engine, autocommit=False, autoflush=False)()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture(scope="session")
def _client(_engine):
    """One app client for the whole run. The database session still changes per test."""
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def client(db_session, _client):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    yield _client
    app.dependency_overrides.clear()


def error_text(response) -> str:
    """Validation and HTTP errors in one string, so a failure shows the reason."""
    try:
        detail = response.json().get("detail")
    except Exception:
        return response.text
    if isinstance(detail, str):
        return detail
    if isinstance(detail, list):
        return " ".join(str(item.get("msg", item)) for item in detail if isinstance(item, dict))
    return response.text


@pytest.fixture()
def admin_user(db_session):
    return make_user(
        db_session,
        email="admin@mobauniverse.com",
        username="admin",
        password="adminpass",
        role=UserRole.admin.value,
    )


@pytest.fixture()
def regular_user(db_session):
    return make_user(
        db_session,
        email="player@example.com",
        username="player",
        password="player1",
    )


@pytest.fixture()
def category(db_session):
    cat = Category(slug="guides", name_ru="Гайды", name_en="Guides")
    db_session.add(cat)
    db_session.commit()
    db_session.refresh(cat)
    return cat


@pytest.fixture()
def published_article(db_session, admin_user, category):
    article = Article(
        slug="mythic-guide",
        category_id=category.id,
        author_id=admin_user.id,
        status=ArticleStatus.published.value,
    )
    article.translations.append(
        ArticleTranslation(
            lang="ru",
            title="Как апнуть миф",
            excerpt="Кратко",
            content="<p>Текст</p>",
        )
    )
    article.translations.append(
        ArticleTranslation(
            lang="en",
            title="How to reach Mythic",
            excerpt="Short",
            content="<p>Text</p>",
        )
    )
    db_session.add(article)
    db_session.commit()
    db_session.refresh(article)
    return article


@pytest.fixture()
def draft_article(db_session, admin_user, category):
    article = Article(
        slug="draft-only",
        category_id=category.id,
        author_id=admin_user.id,
        status=ArticleStatus.draft.value,
    )
    article.translations.append(
        ArticleTranslation(lang="ru", title="Черновик", excerpt="", content="<p>x</p>")
    )
    article.translations.append(
        ArticleTranslation(lang="en", title="Draft", excerpt="", content="<p>x</p>")
    )
    db_session.add(article)
    db_session.commit()
    db_session.refresh(article)
    return article


def auth_header(client: TestClient, email: str, password: str) -> dict[str, str]:
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
