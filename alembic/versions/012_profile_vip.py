"""Store page-visit progress and a 24-hour VIP mark on each profile.

Revision ID: 012_profile_vip
Revises: 011_quiz_covers
Create Date: 2026-11-27
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "012_profile_vip"
down_revision: Union[str, None] = "011_quiz_covers"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "user_profiles",
        sa.Column("nav_count", sa.Integer(), nullable=False, server_default="0"),
    )
    op.add_column("user_profiles", sa.Column("nav_last_path", sa.String(length=255), nullable=True))
    op.add_column("user_profiles", sa.Column("nav_last_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("user_profiles", sa.Column("vip_until", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("user_profiles", "vip_until")
    op.drop_column("user_profiles", "nav_last_at")
    op.drop_column("user_profiles", "nav_last_path")
    op.drop_column("user_profiles", "nav_count")
