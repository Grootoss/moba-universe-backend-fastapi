import os

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse

from app.client_ip import client_ip
from app.config import get_settings
from app.routers import admin, articles, auth, categories, mailbox, pages, profiles, quizzes, seo

settings = get_settings()
_expose_docs = os.getenv("EXPOSE_API_DOCS", "").lower() in {"1", "true", "yes"}

app = FastAPI(
    title="Moba Universe API",
    version="1.0.0",
    docs_url="/docs" if _expose_docs else None,
    redoc_url="/redoc" if _expose_docs else None,
    openapi_url="/openapi.json" if _expose_docs else None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=1024)

app.include_router(auth.router)
app.include_router(articles.router)
app.include_router(categories.router)
app.include_router(profiles.router)
app.include_router(admin.router)
app.include_router(mailbox.router)
app.include_router(quizzes.public_router)
app.include_router(quizzes.admin_router)
app.include_router(pages.public_router)
app.include_router(pages.admin_router)
app.include_router(seo.router)


@app.middleware("http")
async def limit_admin_by_ip(request: Request, call_next):
    if request.url.path.startswith("/api/admin"):
        allow = [item.strip() for item in settings.admin_allow_ips.split(",") if item.strip()]
        if allow and client_ip(request) not in allow:
            return JSONResponse(
                status_code=403,
                content={"detail": "Admin is not available from this network"},
            )
    return await call_next(request)


@app.get("/health")
def health():
    return {"status": "ok"}
