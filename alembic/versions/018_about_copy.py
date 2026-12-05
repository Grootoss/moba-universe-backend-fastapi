"""About page copy, drop the Links page.

Revision ID: 018_about_copy
Revises: 017_profile_region
Create Date: 2026-12-05
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "018_about_copy"
down_revision: Union[str, None] = "017_profile_region"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_ABOUT_RU = (
    "Moba Universe — неофициальный фан-сайт. Его ведут игроки для друзей и тех, кто играет рядом. "
    "Здесь можно почитать гайд, пройти тест и оставить свою страницу в каталоге. Деньги за это не берём."
)
_ABOUT_EN = (
    "Moba Universe is an unofficial fan site. Players run it for friends and for people who play nearby. "
    "You can read a guide, take a test, and add your page to the directory. We do not charge for this."
)
_STUB_RU = "Страница в разработке"
_STUB_EN = "Page in development"


def upgrade() -> None:
    conn = op.get_bind()
    conn.execute(
        sa.text("UPDATE site_pages SET body = :body WHERE slug = 'about' AND lang = 'ru'"),
        {"body": _ABOUT_RU},
    )
    conn.execute(
        sa.text("UPDATE site_pages SET body = :body WHERE slug = 'about' AND lang = 'en'"),
        {"body": _ABOUT_EN},
    )
    conn.execute(sa.text("DELETE FROM site_pages WHERE slug = 'links'"))


def downgrade() -> None:
    conn = op.get_bind()
    conn.execute(
        sa.text("UPDATE site_pages SET body = :body WHERE slug = 'about' AND lang = 'ru'"),
        {"body": _STUB_RU},
    )
    conn.execute(
        sa.text("UPDATE site_pages SET body = :body WHERE slug = 'about' AND lang = 'en'"),
        {"body": _STUB_EN},
    )
    conn.execute(
        sa.text(
            "INSERT INTO site_pages (slug, lang, title, h1, body, blocks) VALUES "
            "('links', 'ru', 'Ссылки', 'Ссылки', :ru, '[]'::jsonb), "
            "('links', 'en', 'Links', 'Links', :en, '[]'::jsonb)"
        ),
        {"ru": _STUB_RU, "en": _STUB_EN},
    )
