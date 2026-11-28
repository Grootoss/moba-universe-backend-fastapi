"""Soft-delete contact requests and let a profile hide test scores.

Revision ID: 015_contacts_tests
Revises: 014_quiz_cover_refresh
Create Date: 2026-11-28
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "015_contacts_tests"
down_revision: Union[str, None] = "014_quiz_cover_refresh"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "user_profiles",
        sa.Column("show_quiz_results", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.add_column(
        "contact_requests",
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("contact_requests", "deleted_at")
    op.drop_column("user_profiles", "show_quiz_results")
