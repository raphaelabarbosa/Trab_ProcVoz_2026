from __future__ import annotations

import sqlite3
from datetime import datetime

from fastapi import HTTPException

from ..services.selection import fixed_themes

# Read-model and permission helpers shared by the group endpoints.
def _current_cycle(conn: sqlite3.Connection, group_id: int) -> sqlite3.Row | None:
    month = datetime.now().strftime("%Y-%m")
    return conn.execute(
        """SELECT * FROM reading_cycles
           WHERE group_id=? AND (cycle_key=? OR cycle_key LIKE ?)
           ORDER BY id DESC LIMIT 1""",
        (group_id, month, month + "-%"),
    ).fetchone()


def _all_finished(conn: sqlite3.Connection, cycle: sqlite3.Row) -> bool:
    row = conn.execute(
        """SELECT COUNT(*) AS total,
                  SUM(CASE WHEN COALESCE(rp.current_page, 0) >= b.page_count THEN 1 ELSE 0 END) AS finished
           FROM group_members gm
           JOIN books b ON b.id=?
           LEFT JOIN reading_progress rp ON rp.cycle_id=? AND rp.user_id=gm.user_id
           WHERE gm.group_id=?""",
        (cycle["selected_book_id"], cycle["id"], cycle["group_id"]),
    ).fetchone()
    return row["total"] > 0 and row["finished"] == row["total"]


def _cycle_can_advance(conn: sqlite3.Connection, cycle: sqlite3.Row) -> bool:
    return bool(cycle["closed_at"]) or _all_finished(conn, cycle)


def _cycle_has_ended(conn: sqlite3.Connection, cycle: sqlite3.Row) -> bool:
    return bool(cycle["closed_at"]) or cycle["cycle_key"][:7] < datetime.now().strftime("%Y-%m") or bool(conn.execute(
        "SELECT 1 FROM reading_cycles WHERE group_id=? AND id>? LIMIT 1",
        (cycle["group_id"], cycle["id"]),
    ).fetchone())


def _membership(conn: sqlite3.Connection, group_id: int, user_id: int) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT * FROM group_members WHERE group_id=? AND user_id=?",
        (group_id, user_id),
    ).fetchone()


def _require_member(conn: sqlite3.Connection, group_id: int, user_id: int) -> sqlite3.Row:
    member = _membership(conn, group_id, user_id)
    if not member:
        raise HTTPException(status_code=403, detail="Entre no clube para acessar esta área.")
    return member


def _require_host(conn: sqlite3.Connection, group_id: int, user_id: int) -> None:
    member = _require_member(conn, group_id, user_id)
    if member["role"] != "host":
        raise HTTPException(status_code=403, detail="Apenas o organizador pode administrar este clube.")


def _require_group_host(conn: sqlite3.Connection, group_id: int, user_id: int) -> sqlite3.Row:
    group = conn.execute("SELECT * FROM reading_groups WHERE id=?", (group_id,)).fetchone()
    if not group:
        raise HTTPException(status_code=404, detail="Clube não encontrado.")
    _require_host(conn, group_id, user_id)
    return group


def _cycle_payload(conn: sqlite3.Connection, cycle: sqlite3.Row) -> dict:
    book = conn.execute(
        "SELECT id, title, author, page_count, cover_url FROM books WHERE id=?",
        (cycle["selected_book_id"],),
    ).fetchone()
    theme = None
    if cycle["theme_id"]:
        theme_row = conn.execute("SELECT id, name FROM themes WHERE id=?", (cycle["theme_id"],)).fetchone()
        theme = dict(theme_row) if theme_row else None
    progress_rows = conn.execute(
        """
        SELECT u.id AS user_id, u.name, gm.role,
               COALESCE(rp.current_page, 0) AS current_page,
               COALESCE(rp.updated_at, gm.joined_at) AS updated_at, rp.completed_at
        FROM group_members gm
        JOIN users u ON u.id=gm.user_id
        LEFT JOIN reading_progress rp ON rp.user_id=gm.user_id AND rp.cycle_id=?
        WHERE gm.group_id=?
        ORDER BY COALESCE(rp.current_page, 0) DESC,
                 COALESCE(rp.updated_at, gm.joined_at) ASC,
                 u.name ASC,
                 u.id ASC
        """,
        (cycle["id"], cycle["group_id"]),
    ).fetchall()
    progress = []
    for row in progress_rows:
        item = dict(row)
        item["percentage"] = round(min(100, item["current_page"] * 100 / book["page_count"]), 1)
        progress.append(item)
    all_finished = bool(progress) and all(item["current_page"] >= book["page_count"] for item in progress)
    reviews = [dict(row) for row in conn.execute(
        """SELECT r.user_id, u.name, r.rating, r.review_text, r.updated_at
           FROM cycle_reviews r JOIN users u ON u.id=r.user_id
           WHERE r.cycle_id=? ORDER BY r.updated_at, r.user_id""", (cycle["id"],)
    )]
    return {
        "id": cycle["id"],
        "cycle_key": cycle["cycle_key"],
        "theme": theme,
        "book": dict(book),
        "reread_required": bool(cycle["reread_required"]),
        "selection_reason": cycle["selection_reason"],
        "created_at": cycle["created_at"],
        "closed_at": cycle["closed_at"],
        "is_closed": bool(cycle["closed_at"]),
        "progress": progress,
        "reviews": reviews,
        "has_ended": _cycle_has_ended(conn, cycle),
        "all_finished": all_finished,
        "can_start_next": bool(cycle["closed_at"]) or all_finished,
    }


def _group_detail(conn: sqlite3.Connection, group_id: int, user_id: int) -> dict:
    member = _require_member(conn, group_id, user_id)
    group = conn.execute(
        """
        SELECT g.*, t.name AS fixed_theme_name
        FROM reading_groups g
        LEFT JOIN themes t ON t.id=g.fixed_theme_id
        WHERE g.id=?
        """,
        (group_id,),
    ).fetchone()
    if not group:
        raise HTTPException(status_code=404, detail="Clube não encontrado.")
    members = [
        dict(row)
        for row in conn.execute(
            """
            SELECT u.id, u.name, gm.role, gm.joined_at, gm.chat_muted
            FROM group_members gm JOIN users u ON u.id=gm.user_id
            WHERE gm.group_id=?
            ORDER BY CASE gm.role WHEN 'host' THEN 0 ELSE 1 END, u.name
            """,
            (group_id,),
        ).fetchall()
    ]
    for item in members:
        item["chat_muted"] = bool(item["chat_muted"])
    cycles = conn.execute(
        "SELECT * FROM reading_cycles WHERE group_id=? ORDER BY substr(cycle_key, 1, 7) DESC, id DESC",
        (group_id,),
    ).fetchall()
    current_cycle = _current_cycle(conn, group_id)
    return {
        "id": group["id"],
        "name": group["name"],
        "description": group["description"],
        "visibility": group["visibility"],
        "theme_mode": group["theme_mode"],
        "fixed_theme": (
            {"id": group["fixed_theme_id"], "name": group["fixed_theme_name"]}
            if group["fixed_theme_id"]
            else None
        ),
        "fixed_themes": fixed_themes(conn, group_id) if group["theme_mode"] == "fixed" else [],
        "invite_code": group["invite_code"] if group["host_user_id"] == user_id else None,
        "my_role": member["role"],
        "chat_enabled": bool(group["chat_enabled"]),
        "my_chat_muted": bool(member["chat_muted"]),
        "members": members,
        "current_cycle": _cycle_payload(conn, current_cycle) if current_cycle else None,
        "history": [_cycle_payload(conn, cycle) for cycle in cycles],
    }
