from __future__ import annotations

import sqlite3
from collections.abc import Iterable


def persist_open_library_book(
    conn: sqlite3.Connection,
    book: dict,
    *,
    extra_theme_names: Iterable[str] = (),
) -> tuple[dict, bool]:
    """Stores an Open Library result locally and returns its BookClub record."""
    external_id = str(book["external_id"]).strip()
    isbn = str(book["isbn"]).strip() if book.get("isbn") else None
    existing = conn.execute(
        """
        SELECT id FROM books
        WHERE COALESCE(external_source, '') <> 'seed'
          AND ((external_source='openlibrary' AND external_id=?)
           OR (? IS NOT NULL AND isbn=?))
        LIMIT 1
        """,
        (external_id, isbn, isbn),
    ).fetchone()
    if existing:
        book_id = existing["id"]
        created = False
    else:
        cur = conn.execute(
            """
            INSERT INTO books(title, author, page_count, isbn, cover_url, external_source, external_id)
            VALUES (?, ?, ?, ?, ?, 'openlibrary', ?)
            """,
            (
                str(book["title"]).strip(),
                str(book["author"]).strip(),
                int(book["page_count"]),
                isbn,
                book.get("cover_url"),
                external_id,
            ),
        )
        book_id = cur.lastrowid
        created = True

    requested_themes = {
        str(name).strip()
        for name in [*(book.get("theme_names") or []), *extra_theme_names]
        if str(name).strip()
    }
    if requested_themes:
        valid_themes = {
            row["name"]: row["id"]
            for row in conn.execute("SELECT id, name FROM themes").fetchall()
        }
        conn.executemany(
            "INSERT OR IGNORE INTO book_themes(book_id, theme_id) VALUES (?, ?)",
            [(book_id, valid_themes[name]) for name in requested_themes if name in valid_themes],
        )

    row = conn.execute(
        """
        SELECT b.*, GROUP_CONCAT(DISTINCT t.name) AS themes
        FROM books b
        LEFT JOIN book_themes bt ON bt.book_id=b.id
        LEFT JOIN themes t ON t.id=bt.theme_id
        WHERE b.id=?
        GROUP BY b.id
        """,
        (book_id,),
    ).fetchone()
    result = dict(row)
    result["themes"] = result["themes"].split(",") if result["themes"] else []
    return result, created
