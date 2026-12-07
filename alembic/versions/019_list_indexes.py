"""Indexes for the public article, quiz, and profile lists.

Revision ID: 019_list_indexes
Revises: 018_about_copy
Create Date: 2026-12-07
"""

from typing import Sequence, Union

from alembic import op

revision: str = "019_list_indexes"
down_revision: Union[str, None] = "018_about_copy"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index("ix_articles_status", "articles", ["status"])
    op.create_index("ix_quizzes_status", "quizzes", ["status"])
    op.create_index("ix_profiles_public_catalog", "user_profiles", ["moderation_status", "is_public"])


def downgrade() -> None:
    op.drop_index("ix_profiles_public_catalog", table_name="user_profiles")
    op.drop_index("ix_quizzes_status", table_name="quizzes")
    op.drop_index("ix_articles_status", table_name="articles")
