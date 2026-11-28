"""Public About and Links pages, plus the admin editor."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_admin
from app.models import SitePage, User
from app.schemas import PageBlockOut, SitePageAdminIn, SitePageAdminOut, SitePageOut
from app.site_pages import PAGE_SLUGS, clean_blocks, ensure_site_pages

public_router = APIRouter(prefix="/api", tags=["pages"])
admin_router = APIRouter(prefix="/api/admin", tags=["admin-pages"])


def _slug(slug: str) -> str:
    value = slug.strip().lower()
    if value not in PAGE_SLUGS:
        raise HTTPException(status_code=404, detail="Page not found")
    return value


def _copy(row: SitePage) -> SitePageOut:
    blocks = [
        PageBlockOut(kind=str(item.get("kind")), label=str(item.get("label") or ""), url=str(item.get("url") or ""))
        for item in (row.blocks or [])
        if isinstance(item, dict)
    ]
    return SitePageOut(slug=row.slug, lang=row.lang, title=row.title, h1=row.h1, body=row.body, blocks=blocks)


def _rows(db: Session, slug: str) -> list[SitePage]:
    ensure_site_pages(db)
    return list(
        db.scalars(select(SitePage).where(SitePage.slug == slug).order_by(SitePage.lang.desc())).all()
    )


@public_router.get("/pages/{slug}", response_model=SitePageOut)
def get_page(slug: str, lang: str = Query("ru"), db: Session = Depends(get_db)):
    page = _slug(slug)
    language = "en" if lang == "en" else "ru"
    row = next((item for item in _rows(db, page) if item.lang == language), None)
    if row is None:
        raise HTTPException(status_code=404, detail="Page not found")
    return _copy(row)


@admin_router.get("/pages/{slug}", response_model=SitePageAdminOut)
def get_admin_page(
    slug: str,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    page = _slug(slug)
    return SitePageAdminOut(slug=page, copies=[_copy(row) for row in _rows(db, page)])


@admin_router.put("/pages/{slug}", response_model=SitePageAdminOut)
def update_admin_page(
    slug: str,
    body: SitePageAdminIn,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    page = _slug(slug)
    by_lang = {item.lang.strip().lower(): item for item in body.copies}
    if set(by_lang) != {"ru", "en"}:
        raise HTTPException(status_code=422, detail="both ru and en copies are required")
    rows = {row.lang: row for row in _rows(db, page)}
    try:
        cleaned = {lang: clean_blocks(copy.blocks) for lang, copy in by_lang.items()}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    for lang, copy in by_lang.items():
        row = rows[lang]
        row.title = copy.title.strip() or row.title
        row.h1 = copy.h1.strip() or row.h1
        row.body = copy.body.strip()
        row.blocks = cleaned[lang]
    db.commit()
    return SitePageAdminOut(slug=page, copies=[_copy(row) for row in _rows(db, page)])
