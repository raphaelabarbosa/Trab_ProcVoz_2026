from __future__ import annotations

import sqlite3

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query

from ..db import get_db
from ..deps import current_user
from ..schemas import ExternalBookImportInput
from ..services.book_import import persist_open_library_book
from ..services.open_library import search_open_library


router = APIRouter(prefix="/api/books", tags=["books"])


@router.get("/themes")
def list_themes(conn: sqlite3.Connection = Depends(get_db)) -> list[dict]:
    return [dict(row) for row in conn.execute("SELECT id, name FROM themes ORDER BY name").fetchall()]


@router.get("/external/search")
def search_external_books(
    q: str = Query(min_length=2, max_length=120),
    limit: int = Query(default=18, ge=1, le=24),
    _user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> list[dict]:
    try:
        books = search_open_library(q.strip(), limit=limit)
    except (httpx.HTTPError, ValueError) as exc:
        raise HTTPException(status_code=502, detail="Não foi possível consultar o Open Library agora.") from exc

    for book in books:
        local = conn.execute(
            """
            SELECT id FROM books
            WHERE COALESCE(external_source, '') <> 'seed'
              AND ((external_source='openlibrary' AND external_id=?)
               OR (? IS NOT NULL AND isbn=?))
            LIMIT 1
            """,
            (book["external_id"], book["isbn"], book["isbn"]),
        ).fetchone()
        book["already_imported"] = bool(local)
        book["local_book_id"] = local["id"] if local else None
        book["already_read"] = bool(
            local
            and conn.execute(
                "SELECT 1 FROM user_read_books WHERE user_id=? AND book_id=?",
                (_user["id"], local["id"]),
            ).fetchone()
        )
    return books


@router.post("/external/import")
def import_external_book(
    payload: ExternalBookImportInput,
    _user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    result, created = persist_open_library_book(conn, payload.model_dump())
    conn.commit()
    result["created"] = created
    return result


@router.get("")
def list_books(
    search: str = "",
    theme_id: int | None = None,
    limit: int = Query(default=80, ge=1, le=200),
    conn: sqlite3.Connection = Depends(get_db),
) -> list[dict]:
    clauses: list[str] = ["COALESCE(b.external_source, '') <> 'seed'"]
    args: list[object] = []
    if search.strip():
        clauses.append("(LOWER(b.title) LIKE ? OR LOWER(b.author) LIKE ?)")
        needle = f"%{search.strip().lower()}%"
        args.extend([needle, needle])
    if theme_id is not None:
        clauses.append("EXISTS (SELECT 1 FROM book_themes bt2 WHERE bt2.book_id=b.id AND bt2.theme_id=?)")
        args.append(theme_id)
    where = "WHERE " + " AND ".join(clauses) if clauses else ""
    args.append(limit)
    rows = conn.execute(
        f"""
        SELECT b.*,
               GROUP_CONCAT(DISTINCT t.name) AS themes
        FROM books b
        LEFT JOIN book_themes bt ON bt.book_id = b.id
        LEFT JOIN themes t ON t.id = bt.theme_id
        {where}
        GROUP BY b.id
        ORDER BY b.title
        LIMIT ?
        """,
        args,
    ).fetchall()
    result = []
    for row in rows:
        item = dict(row)
        item["themes"] = item["themes"].split(",") if item["themes"] else []
        result.append(item)
    return result

