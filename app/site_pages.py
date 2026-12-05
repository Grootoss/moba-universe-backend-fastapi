"""About page: stored copy plus link, image, and YouTube blocks."""

from __future__ import annotations

import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import SitePage

PAGE_SLUGS = ("about",)
_LOCAL_IMAGE = re.compile(r"^/images/[A-Za-z0-9][A-Za-z0-9._-]{0,120}\.(?:png|jpe?g|webp)$", re.IGNORECASE)
_YOUTUBE = re.compile(
    r"(?:youtube\.com/(?:watch\?v=|embed/|shorts/)|youtu\.be/)([A-Za-z0-9_-]{11})"
)
_BARE_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")

ABOUT_BODY = {
    "ru": "Moba Universe — неофициальный фан-сайт. Его ведут игроки для друзей и тех, кто играет рядом. Здесь можно почитать гайд, пройти тест и оставить свою страницу в каталоге. Деньги за это не берём.",
    "en": "Moba Universe is an unofficial fan site. Players run it for friends and for people who play nearby. You can read a guide, take a test, and add your page to the directory. We do not charge for this.",
}

DEFAULTS: dict[str, dict[str, dict[str, str]]] = {
    "about": {
        "ru": {"title": "О сайте", "h1": "О сайте", "body": ABOUT_BODY["ru"]},
        "en": {"title": "About", "h1": "About", "body": ABOUT_BODY["en"]},
    },
}


def ensure_site_pages(db: Session) -> None:
    existing = {
        (row.slug, row.lang)
        for row in db.scalars(select(SitePage)).all()
    }
    added = False
    for slug, copies in DEFAULTS.items():
        for lang, copy in copies.items():
            if (slug, lang) in existing:
                continue
            db.add(
                SitePage(
                    slug=slug,
                    lang=lang,
                    title=copy["title"],
                    h1=copy["h1"],
                    body=copy["body"],
                    blocks=[],
                )
            )
            added = True
    if added:
        db.commit()


def youtube_id(value: str) -> str | None:
    raw = value.strip()
    if _BARE_ID.match(raw):
        return raw
    matched = _YOUTUBE.search(raw)
    return matched.group(1) if matched else None


def clean_blocks(blocks: list) -> list[dict[str, str]]:
    if len(blocks) > 40:
        raise ValueError("at most 40 blocks")
    cleaned: list[dict[str, str]] = []
    for block in blocks:
        kind = str(getattr(block, "kind", "") or "").strip().lower()
        label = str(getattr(block, "label", "") or "").strip()[:200]
        url = str(getattr(block, "url", "") or "").strip()
        if kind == "link":
            if not url.startswith(("http://", "https://")) or len(url) > 500:
                raise ValueError("link must start with http:// or https://")
            cleaned.append({"kind": "link", "label": label or url, "url": url})
        elif kind == "image":
            if not (_LOCAL_IMAGE.match(url) or (url.startswith("https://") and len(url) <= 500)):
                raise ValueError("image must be a local /images file or an https URL")
            cleaned.append({"kind": "image", "label": label, "url": url})
        elif kind == "youtube":
            video = youtube_id(url)
            if not video:
                raise ValueError("youtube link is not recognized")
            cleaned.append({"kind": "youtube", "label": label, "url": video})
        else:
            raise ValueError("block must be a link, image, or youtube clip")
    return cleaned
