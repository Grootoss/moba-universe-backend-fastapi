"""Party status, voice preference, and saved test scores.

Revision ID: 013_party_quiz
Revises: 012_profile_vip
Create Date: 2026-11-27
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "013_party_quiz"
down_revision: Union[str, None] = "012_profile_vip"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "user_profiles",
        sa.Column("party_status", sa.String(length=20), nullable=False, server_default="none"),
    )
    op.add_column(
        "user_profiles",
        sa.Column("voice_chat", sa.String(length=20), nullable=False, server_default=""),
    )
    op.create_table(
        "user_quiz_results",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("quiz_slug", sa.String(length=160), nullable=False),
        sa.Column("game", sa.String(length=32), nullable=False, server_default="mlbb"),
        sa.Column("role", sa.String(length=32), nullable=False, server_default=""),
        sa.Column("score", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("user_id", "quiz_slug", name="uq_user_quiz_result"),
    )
    op.create_index("ix_user_quiz_results_user_id", "user_quiz_results", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_user_quiz_results_user_id", table_name="user_quiz_results")
    op.drop_table("user_quiz_results")
    op.drop_column("user_profiles", "voice_chat")
    op.drop_column("user_profiles", "party_status")
