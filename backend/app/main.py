from __future__ import annotations

import sqlite3

from fastapi import FastAPI, Request
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles

from database.init_db import initialize, migrate

from .config import DATABASE_PATH, FRONTEND_DIR
from .routers import auth, books, groups, users


if not DATABASE_PATH.exists():
    initialize()
else:
    migration_conn = sqlite3.connect(DATABASE_PATH)
    try:
        migrate(migration_conn)
        migration_conn.commit()
    finally:
        migration_conn.close()


app = FastAPI(
    title="BookClub API",
    version="0.1.0",
    description="API local para clubes de leitura, seleção de livros e acompanhamento de progresso.",
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(books.router)
app.include_router(groups.router)


@app.middleware("http")
async def security_headers(request: Request, call_next) -> Response:
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "script-src 'self'; "
        "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
        "font-src 'self' https://fonts.gstatic.com; "
        "img-src 'self' https: data:; "
        "connect-src 'self'; "
        "object-src 'none'; base-uri 'self'; frame-ancestors 'none'"
    )
    if not request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/api/health", tags=["system"])
def health() -> dict:
    return {"status": "ok"}


app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")

