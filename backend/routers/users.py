from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response, status

from ..core.database import DatabaseConnection, get_db
from ..core.dependencies import current_user
from ..schemas.schemas import ProfileUpdateInput


router = APIRouter(prefix="/api/users", tags=["users"])


def _profile(conn: DatabaseConnection, user: dict) -> dict:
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
    user: dict = Depends(current_user),
    conn: DatabaseConnection = Depends(get_db),
) -> dict:
    return _profile(conn, user)


@router.put("/me/profile")
def update_profile(
    payload: ProfileUpdateInput,
    user: dict = Depends(current_user),
    conn: DatabaseConnection = Depends(get_db),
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
    user: dict = Depends(current_user),
    conn: DatabaseConnection = Depends(get_db),
) -> list[dict]:
    theme_filter = "AND EXISTS (SELECT 1 FROM book_themes bx WHERE bx.book_id=b.id AND bx.theme_id=?)" if theme_id else ""
    args: list[object] = [user["id"]]
    if theme_id:
        args.append(theme_id)
    rows = conn.execute(
        f"""
        SELECT b.*, urb.finished_at,
               (SELECT GROUP_CONCAT(DISTINCT t.name)
                FROM book_themes bt JOIN themes t ON t.id=bt.theme_id
                WHERE bt.book_id=b.id) AS themes
        FROM user_read_books urb
        JOIN books b ON b.id=urb.book_id
        WHERE urb.user_id=? {theme_filter}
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


@router.post("/me/read-books/{book_id}", status_code=status.HTTP_201_CREATED)
def add_read_book(
    book_id: int,
    user: dict = Depends(current_user),
    conn: DatabaseConnection = Depends(get_db),
) -> dict:
    if not conn.execute("SELECT 1 FROM books WHERE id=?", (book_id,)).fetchone():
        raise HTTPException(status_code=404, detail="Livro não encontrado.")
    conn.execute(
        """
        INSERT INTO user_read_books(user_id, book_id, finished_at) VALUES (?, ?, CURRENT_DATE)
        ON DUPLICATE KEY UPDATE finished_at=CURRENT_DATE
        """,
        (user["id"], book_id),
    )
    conn.commit()
    return {"ok": True, "book_id": book_id}


@router.delete("/me/read-books/{book_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_read_book(
    book_id: int,
    user: dict = Depends(current_user),
    conn: DatabaseConnection = Depends(get_db),
) -> Response:
    conn.execute("DELETE FROM user_read_books WHERE user_id=? AND book_id=?", (user["id"], book_id))
    conn.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
