"""Email confirmation, reserved test accounts, and quiz SEO text

Revision ID: 009_email_and_seo
Revises: 008_mlbb_quizzes
Create Date: 2026-11-23
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "009_email_and_seo"
down_revision: Union[str, None] = "008_mlbb_quizzes"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Shared password for test12@mobauniverse.com … test20@mobauniverse.com.
# Change it after the first sign-in. These accounts are for mailbox checks.
TEST_PASSWORD = "Mu-test12-20-k7pQ"


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("email_verified", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.create_table(
        "email_tokens",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("purpose", sa.String(length=20), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_email_tokens_user_id", "email_tokens", ["user_id"])
    op.create_index("ix_email_tokens_token_hash", "email_tokens", ["token_hash"], unique=True)
    op.add_column(
        "quiz_translations",
        sa.Column("seo_text", sa.Text(), nullable=False, server_default=""),
    )

    from app.security import hash_password

    bind = op.get_bind()
    password_hash = hash_password(TEST_PASSWORD)
    for number in range(12, 21):
        email = f"test{number}@mobauniverse.com"
        username = f"tester{number}"
        taken = bind.execute(
            sa.text("SELECT 1 FROM users WHERE id = :id OR lower(email) = :email OR lower(username) = :username"),
            {"id": number, "email": email, "username": username},
        ).first()
        if taken:
            continue
        bind.execute(
            sa.text(
                """
                INSERT INTO users (
                    id, email, username, password_hash, role,
                    profile_edit_unlocked, registration_ip, token_version, email_verified
                )
                VALUES (
                    :id, :email, :username, :password_hash, 'user',
                    false, NULL, 0, true
                )
                """
            ),
            {
                "id": number,
                "email": email,
                "username": username,
                "password_hash": password_hash,
            },
        )
        bind.execute(
            sa.text(
                """
                INSERT INTO user_profiles (
                    user_id, nickname, bio, moderation_status, moderation_note, is_public, social_links
                )
                VALUES (:id, :nickname, '', 'draft', '', false, '{}'::jsonb)
                """
            ),
            {"id": number, "nickname": username},
        )
    bind.execute(
        sa.text(
            """
            SELECT setval(
                pg_get_serial_sequence('users', 'id'),
                GREATEST((SELECT COALESCE(MAX(id), 1) FROM users), 20)
            )
            """
        )
    )

    seo_path = Path(__file__).resolve().parents[2] / "app" / "data" / "mlbb_quiz_seo.json"
    if seo_path.is_file():
        rows = json.loads(seo_path.read_text(encoding="utf-8"))
        for row in rows:
            for lang in ("ru", "en"):
                bind.execute(
                    sa.text(
                        """
                        UPDATE quiz_translations
                        SET seo_text = :text
                        WHERE lang = :lang
                          AND quiz_id = (SELECT id FROM quizzes WHERE slug = :slug)
                        """
                    ),
                    {"text": row[lang], "lang": lang, "slug": row["slug"]},
                )


def downgrade() -> None:
    bind = op.get_bind()
    bind.execute(sa.text("DELETE FROM users WHERE id BETWEEN 12 AND 20 AND email LIKE 'test%@mobauniverse.com'"))
    op.drop_column("quiz_translations", "seo_text")
    op.drop_index("ix_email_tokens_token_hash", table_name="email_tokens")
    op.drop_index("ix_email_tokens_user_id", table_name="email_tokens")
    op.drop_table("email_tokens")
    op.drop_column("users", "email_verified")
