from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Response, status

from ..db import get_db
from ..deps import current_user
from ..schemas import ProfileUpdateInput, SkoobImportInput, SkoobPublicImportInput
from ..services.book_import import persist_open_library_book
from ..services.skoob import SkoobAuthError, SkoobUnavailableError, fetch_read_books
from ..services.skoob_public import SkoobPublicProfileError, fetch_public_read_books


router = APIRouter(prefix="/api/users", tags=["users"])


def _mark_book_read(conn: sqlite3.Connection, user_id: int, book_id: int) -> bool:
    exists = conn.execute("SELECT 1 FROM user_read_books WHERE user_id=? AND book_id=?", (user_id, book_id)).fetchone()
    if exists:
        return False
    conn.execute("INSERT INTO user_read_books(user_id, book_id, finished_at) VALUES (?, ?, DATE('now'))", (user_id, book_id))
    return True


def _profile(conn: sqlite3.Connection, user: sqlite3.Row) -> dict:
    themes = [
        dict(row)
        for row in conn.execute(
            """
            SELECT t.id, t.name
            FROM themes t
            JOIN user_theme_preferences p ON p.theme_id=t.id
            WHERE p.user_id=? ORDER BY t.name
            """,
            (user["id"],),
        ).fetchall()
    ]
    return {"id": user["id"], "name": user["name"], "email": user["email"], "themes": themes}


@router.get("/me")
def me(
    user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return _profile(conn, user)


@router.put("/me/profile")
def update_profile(
    payload: ProfileUpdateInput,
    user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    conn.execute("UPDATE users SET name=?, updated_at=CURRENT_TIMESTAMP WHERE id=?", (payload.name.strip(), user["id"]))
    conn.execute("DELETE FROM user_theme_preferences WHERE user_id=?", (user["id"],))
    if payload.theme_ids:
        valid = conn.execute(
            f"SELECT id FROM themes WHERE id IN ({','.join('?' for _ in payload.theme_ids)})",
            payload.theme_ids,
        ).fetchall()
        conn.executemany(
            "INSERT INTO user_theme_preferences(user_id, theme_id) VALUES (?, ?)",
            [(user["id"], row["id"]) for row in valid],
        )
    conn.commit()
    fresh = conn.execute("SELECT * FROM users WHERE id=?", (user["id"],)).fetchone()
    return _profile(conn, fresh)


@router.get("/me/read-books")
def read_books(
    theme_id: int | None = None,
    user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> list[dict]:
    theme_filter = "AND EXISTS (SELECT 1 FROM book_themes bx WHERE bx.book_id=b.id AND bx.theme_id=?)" if theme_id else ""
    args: list[object] = [user["id"]]
    if theme_id:
        args.append(theme_id)
    rows = conn.execute(
        f"""
        SELECT b.*, urb.finished_at, GROUP_CONCAT(DISTINCT t.name) AS themes
        FROM user_read_books urb
        JOIN books b ON b.id=urb.book_id
        LEFT JOIN book_themes bt ON bt.book_id=b.id
        LEFT JOIN themes t ON t.id=bt.theme_id
        WHERE urb.user_id=? {theme_filter}
        GROUP BY b.id, urb.finished_at
        ORDER BY COALESCE(urb.finished_at, '' ) DESC, b.title
        """,
        args,
    ).fetchall()
    result = []
    for row in rows:
        item = dict(row)
        item["themes"] = item["themes"].split(",") if item["themes"] else []
        result.append(item)
    return result


@router.get("/me/cycle-reviews")
def my_cycle_reviews(
    user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> list[dict]:
    return [dict(row) for row in conn.execute(
        """SELECT r.cycle_id, r.rating, r.review_text, r.updated_at,
                  g.id AS group_id, g.name AS group_name,
                  b.id AS book_id, b.title, b.author, b.cover_url
           FROM cycle_reviews r
           JOIN reading_cycles c ON c.id=r.cycle_id
           JOIN reading_groups g ON g.id=c.group_id
           JOIN books b ON b.id=c.selected_book_id
           WHERE r.user_id=? ORDER BY r.updated_at DESC, r.cycle_id DESC""",
        (user["id"],),
    )]


@router.post("/me/read-books/{book_id}", status_code=status.HTTP_201_CREATED)
def add_read_book(
    book_id: int,
    user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    if not conn.execute("SELECT 1 FROM books WHERE id=?", (book_id,)).fetchone():
        raise HTTPException(status_code=404, detail="Livro não encontrado.")
    conn.execute(
        "INSERT OR REPLACE INTO user_read_books(user_id, book_id, finished_at) VALUES (?, ?, DATE('now'))",
        (user["id"], book_id),
    )
    conn.commit()
    return {"ok": True, "book_id": book_id}


@router.post("/me/read-books/import-skoob")
def import_skoob_read_books(
    payload: SkoobImportInput,
    user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    try:
        skoob_books = fetch_read_books(payload.token)
    except SkoobAuthError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except SkoobUnavailableError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    created_books = 0
    marked_read = 0
    already_read = 0
    skipped = 0

    for imported in skoob_books:
        existing = conn.execute(
            """
            SELECT id FROM books
            WHERE external_source='skoob' AND external_id=?
            LIMIT 1
            """,
            (imported["external_id"],),
        ).fetchone()

        if not existing and imported["isbn"]:
            existing = conn.execute(
                "SELECT id FROM books WHERE isbn=? AND COALESCE(external_source, '') <> 'seed' LIMIT 1",
                (imported["isbn"],),
            ).fetchone()

        if not existing:
            existing = conn.execute(
                """
                SELECT id FROM books
                WHERE LOWER(TRIM(title))=LOWER(TRIM(?))
                  AND LOWER(TRIM(author))=LOWER(TRIM(?))
                  AND COALESCE(external_source, '') <> 'seed'
                LIMIT 1
                """,
                (imported["title"], imported["author"]),
            ).fetchone()

        if existing:
            book_id = existing["id"]
        else:
            if not imported["page_count"]:
                skipped += 1
                continue
            cur = conn.execute(
                """
                INSERT INTO books(title, author, page_count, isbn, cover_url, external_source, external_id)
                VALUES (?, ?, ?, ?, ?, 'skoob', ?)
                """,
                (
                    imported["title"],
                    imported["author"],
                    imported["page_count"],
                    imported["isbn"],
                    imported["cover_url"],
                    imported["external_id"],
                ),
            )
            book_id = cur.lastrowid
            created_books += 1

        current = conn.execute(
            "SELECT finished_at FROM user_read_books WHERE user_id=? AND book_id=?",
            (user["id"], book_id),
        ).fetchone()
        if current:
            already_read += 1
            if not current["finished_at"] and imported["finished_at"]:
                conn.execute(
                    "UPDATE user_read_books SET finished_at=? WHERE user_id=? AND book_id=?",
                    (imported["finished_at"], user["id"], book_id),
                )
            continue

        conn.execute(
            "INSERT INTO user_read_books(user_id, book_id, finished_at) VALUES (?, ?, ?)",
            (user["id"], book_id, imported["finished_at"]),
        )
        marked_read += 1

    conn.commit()
    return {
        "found": len(skoob_books),
        "created_books": created_books,
        "marked_read": marked_read,
        "already_read": already_read,
        "skipped": skipped,
    }


@router.post("/me/read-books/import-skoob-public")
def import_skoob_public_read_books(
    payload: SkoobPublicImportInput,
    user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    try:
        imported = fetch_public_read_books(payload.username)
    except SkoobPublicProfileError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except SkoobUnavailableError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    marked_read = 0
    for item in imported:
        if not item["page_count"]:
            continue
        existing, _ = persist_open_library_book(conn, {
            **item,
            "external_id": f"skoob-public-{item['external_id']}",
            "theme_names": [],
        })
        marked_read += int(_mark_book_read(conn, user["id"], existing["id"]))
    conn.commit()
    return {"found": len(imported), "marked_read": marked_read}


@router.delete("/me/read-books/{book_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_read_book(
    book_id: int,
    user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> Response:
    conn.execute("DELETE FROM user_read_books WHERE user_id=? AND book_id=?", (user["id"], book_id))
    conn.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
