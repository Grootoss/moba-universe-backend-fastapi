"""About and Links pages with a development stub in both languages.

Revision ID: 016_site_pages
Revises: 015_contacts_tests
Create Date: 2026-11-28
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "016_site_pages"
down_revision: Union[str, None] = "015_contacts_tests"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_ROWS = (
    ("about", "ru", "О сайте", "О сайте", "Страница в разработке"),
    ("about", "en", "About", "About", "Page in development"),
    ("links", "ru", "Ссылки", "Ссылки", "Страница в разработке"),
    ("links", "en", "Links", "Links", "Page in development"),
)


def upgrade() -> None:
    op.create_table(
        "site_pages",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("slug", sa.String(length=32), nullable=False),
        sa.Column("lang", sa.String(length=8), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("h1", sa.String(length=200), nullable=False),
        sa.Column("body", sa.Text(), nullable=False, server_default=""),
        sa.Column("blocks", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("slug", "lang", name="uq_site_page_lang"),
    )
    site_pages = sa.table(
        "site_pages",
        sa.column("slug", sa.String),
        sa.column("lang", sa.String),
        sa.column("title", sa.String),
        sa.column("h1", sa.String),
        sa.column("body", sa.Text),
        sa.column("blocks", postgresql.JSONB),
    )
    op.bulk_insert(
        site_pages,
        [
            {"slug": slug, "lang": lang, "title": title, "h1": heading, "body": body, "blocks": []}
            for slug, lang, title, heading, body in _ROWS
        ],
    )


def downgrade() -> None:
    op.drop_table("site_pages")
