from __future__ import annotations

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query

from ..core.database import DatabaseConnection, get_db
from ..core.dependencies import current_user
from ..schemas.schemas import ExternalBookImportInput
from ..services.open_library import search_open_library


router = APIRouter(prefix="/api/books", tags=["books"])


@router.get("/themes")
def list_themes(conn: DatabaseConnection = Depends(get_db)) -> list[dict]:
    return [dict(row) for row in conn.execute("SELECT id, name FROM themes ORDER BY name").fetchall()]


@router.get("/external/search")
def search_external_books(
    q: str = Query(min_length=2, max_length=120),
    limit: int = Query(default=18, ge=1, le=24),
    conn: DatabaseConnection = Depends(get_db),
) -> list[dict]:
    try:
        books = search_open_library(q.strip(), limit=limit)
    except (httpx.HTTPError, ValueError) as exc:
        raise HTTPException(status_code=502, detail="Não foi possível consultar o Open Library agora.") from exc

    for book in books:
        local = conn.execute(
            """
            SELECT id FROM books
            WHERE (external_source='openlibrary' AND external_id=?)
               OR (? IS NOT NULL AND isbn=?)
            LIMIT 1
            """,
            (book["external_id"], book["isbn"], book["isbn"]),
        ).fetchone()
        book["already_imported"] = bool(local)
        book["local_book_id"] = local["id"] if local else None
    return books


@router.post("/external/import")
def import_external_book(
    payload: ExternalBookImportInput,
    _user: dict = Depends(current_user),
    conn: DatabaseConnection = Depends(get_db),
) -> dict:
    existing = conn.execute(
        """
        SELECT id FROM books
        WHERE (external_source='openlibrary' AND external_id=?)
           OR (? IS NOT NULL AND isbn=?)
        LIMIT 1
        """,
        (payload.external_id, payload.isbn, payload.isbn),
    ).fetchone()
    if existing:
        book_id = existing["id"]
        created = False
    else:
        cur = conn.execute(
            """
            INSERT INTO Books(book_name, publi_id, page_count, isbn, cover_url, external_source, external_id)
            VALUES (?, NULL, ?, ?, ?, 'openlibrary', ?)
            """,
            (
                payload.title.strip(),
                payload.page_count,
                payload.isbn.strip() if payload.isbn else None,
                payload.cover_url,
                payload.external_id.strip(),
            ),
        )
        book_id = cur.lastrowid
        created = True

        author_names = [name.strip() for name in payload.author.split(",") if name.strip()]
        for author_name in author_names:
            conn.execute("INSERT IGNORE INTO Author(author_name) VALUES (?)", (author_name,))
        conn.executemany(
            """
            INSERT IGNORE INTO Book_Authors(book_id, author_id)
            SELECT ?, author_id FROM Author WHERE author_name=?
            """,
            [(book_id, author_name) for author_name in author_names],
        )
        valid_themes = {
            row["name"]: row["id"]
            for row in conn.execute("SELECT id, name FROM themes").fetchall()
        }
        theme_ids = [valid_themes[name] for name in payload.theme_names if name in valid_themes]
        conn.executemany(
            "INSERT IGNORE INTO book_themes(book_id, theme_id) VALUES (?, ?)",
            [(book_id, theme_id) for theme_id in theme_ids],
        )
        conn.commit()

    row = conn.execute(
        """
        SELECT b.*,
               (SELECT GROUP_CONCAT(DISTINCT t.name)
                FROM book_themes bt JOIN themes t ON t.id=bt.theme_id
                WHERE bt.book_id=b.id) AS themes
        FROM books b
        WHERE b.id=?
        """,
        (book_id,),
    ).fetchone()
    result = dict(row)
    result["themes"] = result["themes"].split(",") if result["themes"] else []
    result["created"] = created
    return result


@router.get("")
def list_books(
    search: str = "",
    theme_id: int | None = None,
    limit: int = Query(default=80, ge=1, le=200),
    conn: DatabaseConnection = Depends(get_db),
) -> list[dict]:
    clauses: list[str] = []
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
               (SELECT GROUP_CONCAT(DISTINCT t.name)
                FROM book_themes bt JOIN themes t ON t.id=bt.theme_id
                WHERE bt.book_id=b.id) AS themes
        FROM books b
        {where}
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
