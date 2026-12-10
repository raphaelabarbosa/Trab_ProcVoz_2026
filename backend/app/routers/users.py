from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Response, status

from ..db import get_db
from ..deps import current_user
from ..schemas import ProfileUpdateInput, SkoobImportInput, SkoobPublicImportInput
from ..services.skoob import SkoobAuthError, SkoobUnavailableError, fetch_read_books
from ..services.skoob_public import SkoobPublicProfileError, fetch_public_read_books


router = APIRouter(prefix="/api/users", tags=["users"])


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


@router.get("/me/wishlist")
def get_wishlist(
    user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> list[dict]:
    return [dict(row) for row in conn.execute(
        """SELECT b.id, b.title, b.author, b.page_count, b.cover_url, w.added_at
           FROM user_wishlist w JOIN books b ON b.id=w.book_id
           WHERE w.user_id=? ORDER BY w.added_at DESC, b.title, b.id""",
        (user["id"],),
    )]


@router.put("/me/wishlist/{book_id}", status_code=status.HTTP_204_NO_CONTENT)
def save_wishlist_book(
    book_id: int,
    user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> Response:
    user_id = user["id"]
    with conn:
        conn.execute("BEGIN IMMEDIATE")
        if not conn.execute("SELECT 1 FROM books WHERE id=?", (book_id,)).fetchone():
            raise HTTPException(status_code=404, detail="Livro não encontrado.")
        if conn.execute("SELECT 1 FROM user_read_books WHERE user_id=? AND book_id=?", (user_id, book_id)).fetchone():
            raise HTTPException(status_code=409, detail="Este livro já está no seu histórico.")
        conn.execute("INSERT OR IGNORE INTO user_wishlist(user_id, book_id) VALUES (?, ?)", (user_id, book_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("/me/wishlist/{book_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_wishlist_book(
    book_id: int,
    user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> Response:
    with conn:
        conn.execute("DELETE FROM user_wishlist WHERE user_id=? AND book_id=?", (user["id"], book_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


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

    return _save_skoob_books(conn, user["id"], skoob_books)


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
    return _save_skoob_books(conn, user["id"], imported)


def _find_skoob_book(conn: sqlite3.Connection, user_id: int, book: dict) -> sqlite3.Row | None:
    existing = conn.execute(
        """SELECT b.id FROM books b
           LEFT JOIN user_read_books r ON r.book_id=b.id AND r.user_id=?
           WHERE (b.external_source='skoob' AND b.external_id=?)
              OR (b.external_source='openlibrary' AND b.external_id=?)
           ORDER BY r.book_id IS NULL, b.external_source<>'skoob', b.id LIMIT 1""",
        (user_id, book["external_id"], f"skoob-public-{book['external_id']}"),
    ).fetchone()
    if existing:
        return existing
    if book["isbn"]:
        existing = conn.execute(
            "SELECT id FROM books WHERE isbn=? AND COALESCE(external_source, '') <> 'seed' ORDER BY id LIMIT 1",
            (book["isbn"],),
        ).fetchone()
        if existing:
            return existing
    return conn.execute(
        """SELECT id FROM books
           WHERE LOWER(TRIM(title))=LOWER(TRIM(?)) AND LOWER(TRIM(author))=LOWER(TRIM(?))
             AND COALESCE(external_source, '') <> 'seed'
           ORDER BY id LIMIT 1""",
        (book["title"], book["author"]),
    ).fetchone()


def _save_skoob_books(conn: sqlite3.Connection, user_id: int, books: list[dict]) -> dict:
    counts = {"found": len(books), "created_books": 0, "marked_read": 0, "already_read": 0, "skipped": 0}
    with conn:
        conn.execute("BEGIN IMMEDIATE")
        for book in books:
            existing = _find_skoob_book(conn, user_id, book)
            if existing:
                book_id = existing["id"]
            elif book["page_count"]:
                book_id = conn.execute(
                    """INSERT INTO books(title, author, page_count, isbn, cover_url, external_source, external_id)
                       VALUES (?, ?, ?, ?, ?, 'skoob', ?)""",
                    (book["title"], book["author"], book["page_count"], book["isbn"], book["cover_url"], book["external_id"]),
                ).lastrowid
                counts["created_books"] += 1
            else:
                counts["skipped"] += 1
                continue

            inserted = conn.execute(
                """INSERT INTO user_read_books(user_id, book_id, finished_at) VALUES (?, ?, ?)
                   ON CONFLICT(user_id, book_id) DO NOTHING""",
                (user_id, book_id, book["finished_at"]),
            )
            if inserted.rowcount:
                counts["marked_read"] += 1
            else:
                counts["already_read"] += 1
                if book["finished_at"]:
                    conn.execute(
                        "UPDATE user_read_books SET finished_at=? WHERE user_id=? AND book_id=? AND finished_at IS NULL",
                        (book["finished_at"], user_id, book_id),
                    )
    return counts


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


@router.delete("/me/read-books/{book_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_read_book(
    book_id: int,
    user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> Response:
    conn.execute("DELETE FROM user_read_books WHERE user_id=? AND book_id=?", (user["id"], book_id))
    conn.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
