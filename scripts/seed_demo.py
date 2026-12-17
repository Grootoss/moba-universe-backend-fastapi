"""Local-only demo data: 10 guides across 10 categories and 9 public test players.

This script is intentionally not called by `scripts/seed.py`, `reset_db.py`,
migrations or the Docker image. It refuses to run unless the database host is
local (localhost / 127.0.0.1 / ::1).

Usage (from the backend/ directory, with the virtualenv active):

    python scripts/seed_demo.py          # create or refresh demo rows
    python scripts/seed_demo.py --purge  # remove demo rows only
"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select
from sqlalchemy.engine import make_url

from app.config import get_settings
from app.database import SessionLocal
from app.models import (
    Article,
    ArticleStatus,
    ArticleTranslation,
    Category,
    ModerationStatus,
    User,
    UserGameRank,
    UserProfile,
    UserRole,
)
from app.security import hash_password
from content.demo_seed_data import (
    DEMO_ARTICLES,
    DEMO_CATEGORY,
    DEMO_PASSWORD,
    DEMO_USERS,
)

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}
ADMIN_EMAIL = "admin@mobauniverse.com"


def _assert_local_database() -> None:
    url = make_url(get_settings().database_url)
    host = (url.host or "").strip().lower()
    if host not in LOCAL_HOSTS:
        raise SystemExit(
            "Refusing to seed demo data: database host "
            f"{host or '<empty>'!r} is not local. Demo data is for local "
            "development only. Point DATABASE_URL at localhost/127.0.0.1."
        )


def _ensure_category(db, data: dict[str, str]) -> Category:
    category = db.scalar(select(Category).where(Category.slug == data["slug"]))
    if category:
        category.name_ru = data["name_ru"]
        category.name_en = data["name_en"]
        return category
    category = Category(slug=data["slug"], name_ru=data["name_ru"], name_en=data["name_en"])
    db.add(category)
    db.flush()
    print(f"Category: {category.slug}")
    return category


def _upsert_article(db, admin: User, data: dict) -> Article:
    category = db.scalar(select(Category).where(Category.slug == data["category"]))
    if not category:
        raise SystemExit(f"Category {data['category']!r} does not exist; seed base data first.")

    article = db.scalar(select(Article).where(Article.slug == data["slug"]))
    if article:
        article.category = category
        article.author_id = admin.id
        article.status = ArticleStatus.published.value
        article.cover_image = data["cover_image"]
        article.cover_thumb = None
        for tr in list(article.translations):
            db.delete(tr)
        db.flush()
        action = "Updated"
    else:
        article = Article(
            slug=data["slug"],
            category=category,
            author_id=admin.id,
            status=ArticleStatus.published.value,
            cover_image=data["cover_image"],
        )
        db.add(article)
        db.flush()
        action = "Created"

    for lang, tr in data["translations"].items():
        db.add(
            ArticleTranslation(
                article_id=article.id,
                lang=lang,
                title=tr["title"],
                excerpt=tr["excerpt"],
                content=tr["content"],
                mlbb_example=tr["mlbb_example"],
            )
        )
    db.flush()
    print(f"{action} article {data['slug']} [{data['category']}]")
    return article


def _upsert_user(db, data: dict) -> User:
    user = db.scalar(select(User).where(User.email == data["email"]))
    if user:
        user.username = data["username"]
        user.password_hash = hash_password(DEMO_PASSWORD)
        user.role = UserRole.user.value
        user.email_verified = True
        user.profile_edit_unlocked = True
        action = "Updated"
    else:
        user = User(
            email=data["email"],
            username=data["username"],
            password_hash=hash_password(DEMO_PASSWORD),
            role=UserRole.user.value,
            email_verified=True,
            profile_edit_unlocked=True,
        )
        db.add(user)
        db.flush()
        action = "Created"

    profile = db.scalar(select(UserProfile).where(UserProfile.user_id == user.id))
    if not profile:
        profile = UserProfile(user_id=user.id, nickname=data["nickname"])
        db.add(profile)
        db.flush()

    telegram = next(
        (c["url"] for c in data.get("social_links", []) if c["label"].lower() == "telegram"),
        None,
    )
    profile.nickname = data["nickname"]
    profile.bio = data["bio"]
    profile.telegram_url = telegram
    profile.social_links = data.get("social_links", [])
    profile.moderation_status = ModerationStatus.approved.value
    profile.moderation_note = ""
    profile.is_public = True
    profile.party_status = data.get("party_status", "none")
    profile.server_region = data.get("server_region", "")
    profile.voice_chat = data.get("voice_chat", "")
    profile.show_quiz_results = True
    vip_days = int(data.get("vip_days", 0))
    profile.vip_until = (
        datetime.now(timezone.utc) + timedelta(days=vip_days) if vip_days > 0 else None
    )

    profile.game_ranks.clear()
    db.flush()
    for idx, game in enumerate(data.get("games", [])):
        db.add(
            UserGameRank(
                profile_id=profile.id,
                game=game["game"],
                rank=game["rank"],
                roles=list(game.get("roles", [])),
                sort_order=idx,
            )
        )
    db.flush()
    print(f"{action} demo user /user/{user.id} ({data['nickname']}, {data['email']})")
    return user


def seed_demo() -> None:
    _assert_local_database()
    db = SessionLocal()
    try:
        admin = db.scalar(select(User).where(User.email == ADMIN_EMAIL))
        if not admin:
            admin = db.scalar(
                select(User).where(User.role == UserRole.admin.value).order_by(User.id)
            )
        if not admin:
            raise SystemExit(
                f"Admin user not found ({ADMIN_EMAIL}). Run scripts/seed.py first."
            )

        _ensure_category(db, DEMO_CATEGORY)
        for article in DEMO_ARTICLES:
            _upsert_article(db, admin, article)
        for user in DEMO_USERS:
            _upsert_user(db, user)

        db.commit()
        print(
            f"Demo seed OK: {len(DEMO_ARTICLES)} articles, "
            f"{len(DEMO_USERS)} users (password: {DEMO_PASSWORD})"
        )
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def purge_demo() -> None:
    _assert_local_database()
    db = SessionLocal()
    try:
        slugs = [a["slug"] for a in DEMO_ARTICLES]
        removed_articles = 0
        for article in db.scalars(select(Article).where(Article.slug.in_(slugs))).all():
            db.delete(article)
            removed_articles += 1
        db.flush()

        removed_users = 0
        emails = [u["email"] for u in DEMO_USERS]
        for user in db.scalars(select(User).where(User.email.in_(emails))).all():
            db.delete(user)
            removed_users += 1
        db.flush()

        category = db.scalar(select(Category).where(Category.slug == DEMO_CATEGORY["slug"]))
        if category and not category.articles:
            db.delete(category)
            db.flush()

        db.commit()
        print(f"Demo purge OK: removed {removed_articles} articles, {removed_users} users")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--purge",
        action="store_true",
        help="delete only the demo articles, demo users and the demo category",
    )
    args = parser.parse_args()
    if args.purge:
        purge_demo()
    else:
        seed_demo()


if __name__ == "__main__":
    main()
