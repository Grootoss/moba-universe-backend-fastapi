"""Point every MLBB test at its cinematic cover again.

Revision ID: 014_quiz_cover_refresh
Revises: 013_party_quiz
Create Date: 2026-11-27
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "014_quiz_cover_refresh"
down_revision: Union[str, None] = "013_party_quiz"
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
    # Previous revision already stored /images/{slug}.jpg. Only the files changed.
    pass
