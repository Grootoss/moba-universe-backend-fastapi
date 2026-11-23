"""Show the reserved test accounts in the public player list

Revision ID: 010_public_test_users
Revises: 009_email_and_seo
Create Date: 2026-11-23
"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "010_public_test_users"
down_revision: Union[str, None] = "009_email_and_seo"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Same password as 009 for test12 … test20. test11 uses it too.
TEST_PASSWORD = "Mu-test12-20-k7pQ"


def upgrade() -> None:
    from app.security import hash_password

    bind = op.get_bind()
    password_hash = hash_password(TEST_PASSWORD)
    for number in range(11, 21):
        email = f"test{number}@mobauniverse.com"
        username = f"tester{number}"
        existing = bind.execute(
            sa.text(
                """
                SELECT id, lower(email) AS email
                FROM users
                WHERE id = :id OR lower(email) = :email OR lower(username) = :username
                """
            ),
            {"id": number, "email": email, "username": username},
        ).first()
        if existing is not None and existing.email != email:
            continue
        user_id = number
        if existing is None:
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
        else:
            user_id = existing.id
        profile = bind.execute(
            sa.text("SELECT id FROM user_profiles WHERE user_id = :id"),
            {"id": user_id},
        ).first()
        if profile is None:
            bind.execute(
                sa.text(
                    """
                    INSERT INTO user_profiles (
                        user_id, nickname, bio, moderation_status, moderation_note, is_public, social_links
                    )
                    VALUES (:id, :nickname, '', 'approved', '', true, '{}'::jsonb)
                    """
                ),
                {"id": user_id, "nickname": username},
            )
        else:
            bind.execute(
                sa.text(
                    """
                    UPDATE user_profiles
                    SET moderation_status = 'approved',
                        is_public = true,
                        nickname = :nickname
                    WHERE user_id = :id
                    """
                ),
                {"id": user_id, "nickname": username},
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


def downgrade() -> None:
    bind = op.get_bind()
    bind.execute(
        sa.text(
            """
            UPDATE user_profiles
            SET moderation_status = 'draft', is_public = false
            WHERE user_id IN (
                SELECT id FROM users
                WHERE id BETWEEN 11 AND 20
                  AND email LIKE 'test%@mobauniverse.com'
            )
            """
        )
    )
