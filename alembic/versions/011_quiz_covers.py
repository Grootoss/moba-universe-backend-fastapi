"""Point the published MLBB tests at their generated covers.

Revision ID: 011_quiz_covers
Revises: 010_public_test_users
Create Date: 2026-11-25
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "011_quiz_covers"
down_revision: Union[str, None] = "010_public_test_users"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _slugs() -> list[str]:
    path = Path(__file__).resolve().parents[2] / "app" / "data" / "mlbb_quizzes.json"
    return [quiz["slug"] for quiz in json.loads(path.read_text(encoding="utf-8"))]


def upgrade() -> None:
    bind = op.get_bind()
    for slug in _slugs():
        bind.execute(
            sa.text("UPDATE quizzes SET cover_image = :cover WHERE slug = :slug"),
            {"cover": f"/images/{slug}.jpg", "slug": slug},
        )


def downgrade() -> None:
    bind = op.get_bind()
    bind.execute(
        sa.text(
            """
            UPDATE quizzes
            SET cover_image = '/images/quiz/' || COALESCE(NULLIF(role, ''), 'roam') || '-1.svg'
            WHERE cover_image LIKE '/images/%.jpg'
              AND cover_image NOT LIKE '/images/thumbs/%'
              AND cover_image NOT LIKE '/images/promo/%'
            """
        )
    )
