from __future__ import annotations

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from .core.config import FRONTEND_DIR
from .routers import auth, books, groups, users


app = FastAPI(
    title="BookClub API",
    version="0.1.0",
    description="API local para clubes de leitura, seleção de livros e acompanhamento de progresso.",
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(books.router)
app.include_router(groups.router)


@app.get("/api/health", tags=["system"])
def health() -> dict:
    return {"status": "ok"}


app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
