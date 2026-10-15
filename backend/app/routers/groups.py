from __future__ import annotations

import secrets
import sqlite3
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Response, status

from ..db import get_db
from ..deps import current_user
from ..schemas import CycleSelectInput, GroupCreateInput, GroupJoinInput, ProgressInput
from ..services.selection import choose_book, preview_selection


router = APIRouter(prefix="/api/groups", tags=["groups"])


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
               COALESCE(rp.updated_at, gm.joined_at) AS updated_at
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
        "all_finished": bool(progress) and all(item["current_page"] >= book["page_count"] for item in progress),
        "can_start_next": bool(cycle["closed_at"]) or (
            bool(progress) and all(item["current_page"] >= book["page_count"] for item in progress)
        ),
    }


def _group_detail(conn: sqlite3.Connection, group_id: int, user_id: int) -> dict:
    _require_member(conn, group_id, user_id)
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
            SELECT u.id, u.name, gm.role, gm.joined_at
            FROM group_members gm JOIN users u ON u.id=gm.user_id
            WHERE gm.group_id=?
            ORDER BY CASE gm.role WHEN 'host' THEN 0 ELSE 1 END, u.name
            """,
            (group_id,),
        ).fetchall()
    ]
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
        "invite_code": group["invite_code"] if group["host_user_id"] == user_id else None,
        "my_role": _membership(conn, group_id, user_id)["role"],
        "members": members,
        "current_cycle": _cycle_payload(conn, current_cycle) if current_cycle else None,
        "history": [_cycle_payload(conn, cycle) for cycle in cycles[:12]],
    }


@router.get("")
def list_groups(
    user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> list[dict]:
    rows = conn.execute(
        """
        SELECT g.id, g.name, g.description, g.visibility, g.theme_mode,
               t.name AS fixed_theme_name,
               COUNT(DISTINCT gm_all.user_id) AS member_count,
               gm_me.role AS my_role
        FROM reading_groups g
        LEFT JOIN themes t ON t.id=g.fixed_theme_id
        LEFT JOIN group_members gm_all ON gm_all.group_id=g.id
        LEFT JOIN group_members gm_me ON gm_me.group_id=g.id AND gm_me.user_id=?
        WHERE g.visibility='public' OR gm_me.user_id IS NOT NULL
        GROUP BY g.id, gm_me.role
        ORDER BY CASE WHEN gm_me.user_id IS NOT NULL THEN 0 ELSE 1 END, g.created_at DESC
        """,
        (user["id"],),
    ).fetchall()
    return [dict(row) for row in rows]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_group(
    payload: GroupCreateInput,
    user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    if payload.theme_mode == "fixed":
        if not payload.fixed_theme_id or not conn.execute("SELECT 1 FROM themes WHERE id=?", (payload.fixed_theme_id,)).fetchone():
            raise HTTPException(status_code=422, detail="Escolha um tema válido para o clube de tema fixo.")
    else:
        payload.fixed_theme_id = None

    invite_code = secrets.token_hex(8).upper()
    cur = conn.execute(
        """
        INSERT INTO reading_groups(name, description, host_user_id, visibility, theme_mode, fixed_theme_id, invite_code)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            payload.name.strip(),
            payload.description.strip(),
            user["id"],
            payload.visibility,
            payload.theme_mode,
            payload.fixed_theme_id,
            invite_code,
        ),
    )
    group_id = cur.lastrowid
    conn.execute(
        "INSERT INTO group_members(group_id, user_id, role) VALUES (?, ?, 'host')",
        (group_id, user["id"]),
    )
    conn.commit()
    return _group_detail(conn, group_id, user["id"])


@router.post("/join")
def join_group_by_code(
    payload: GroupJoinInput,
    user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    code = (payload.invite_code or "").strip().upper()
    if not code:
        raise HTTPException(status_code=422, detail="Informe o código de convite.")
    group = conn.execute("SELECT * FROM reading_groups WHERE invite_code=?", (code,)).fetchone()
    if not group:
        raise HTTPException(status_code=404, detail="Nenhum clube encontrado com este código.")
    if not _membership(conn, group["id"], user["id"]):
        conn.execute(
            "INSERT INTO group_members(group_id, user_id, role) VALUES (?, ?, 'member')",
            (group["id"], user["id"]),
        )
        conn.commit()
    return _group_detail(conn, group["id"], user["id"])


@router.post("/{group_id}/join")
def join_group(
    group_id: int,
    payload: GroupJoinInput,
    user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    group = conn.execute("SELECT * FROM reading_groups WHERE id=?", (group_id,)).fetchone()
    if not group:
        raise HTTPException(status_code=404, detail="Clube não encontrado.")
    if _membership(conn, group_id, user["id"]):
        return _group_detail(conn, group_id, user["id"])
    if group["visibility"] == "private" and (payload.invite_code or "").strip().upper() != group["invite_code"]:
        raise HTTPException(status_code=403, detail="Código de convite inválido.")
    conn.execute(
        "INSERT INTO group_members(group_id, user_id, role) VALUES (?, ?, 'member')",
        (group_id, user["id"]),
    )
    conn.commit()
    return _group_detail(conn, group_id, user["id"])


@router.get("/{group_id}")
def group_detail(
    group_id: int,
    user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return _group_detail(conn, group_id, user["id"])


@router.delete("/{group_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_group(
    group_id: int,
    user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> Response:
    with conn:
        if not conn.in_transaction:
            conn.execute("BEGIN IMMEDIATE")
        _require_group_host(conn, group_id, user["id"])
        # Foreign keys cascade to memberships, cycles and their progress only.
        conn.execute("DELETE FROM reading_groups WHERE id=?", (group_id,))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("/{group_id}/members/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_member(
    group_id: int,
    member_id: int,
    user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> Response:
    with conn:
        if not conn.in_transaction:
            conn.execute("BEGIN IMMEDIATE")
        group = _require_group_host(conn, group_id, user["id"])
        member = _membership(conn, group_id, member_id)
        if not member:
            raise HTTPException(status_code=404, detail="Membro não encontrado neste clube.")
        if member["role"] == "host" or member_id == group["host_user_id"]:
            raise HTTPException(status_code=409, detail="O organizador não pode ser removido do próprio clube.")
        conn.execute("DELETE FROM group_members WHERE group_id=? AND user_id=?", (group_id, member_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{group_id}/selection-preview")
def selection_preview(
    group_id: int,
    user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    _require_host(conn, group_id, user["id"])
    current = _current_cycle(conn, group_id)
    if current and not _cycle_can_advance(conn, current):
        raise HTTPException(status_code=409, detail="Todos os membros precisam concluir a leitura atual antes de escolher o próximo livro.")
    try:
        return preview_selection(conn, group_id, candidate_limit=None).to_dict()
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/{group_id}/cycles", status_code=status.HTTP_201_CREATED)
def select_cycle(
    group_id: int,
    payload: CycleSelectInput,
    user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    # Serialize the completion check and creation so concurrent confirmations
    # cannot start two new readings from the same completed cycle.
    with conn:
        if not conn.in_transaction:
            conn.execute("BEGIN IMMEDIATE")
        _require_host(conn, group_id, user["id"])
        return _select_cycle(conn, group_id, payload)


def _select_cycle(conn: sqlite3.Connection, group_id: int, payload: CycleSelectInput) -> dict:
    current = _current_cycle(conn, group_id)
    if payload.expected_cycle_id is not None and (not current or current["id"] != payload.expected_cycle_id):
        raise HTTPException(status_code=409, detail="A leitura atual mudou. Atualize o clube antes de confirmar.")
    if current and not _cycle_can_advance(conn, current):
        raise HTTPException(status_code=409, detail="Todos os membros precisam concluir a leitura atual antes de escolher o próximo livro.")
    cycle_key = payload.cycle_key or datetime.now().strftime("%Y-%m")
    if payload.cycle_key is None and current:
        month = datetime.now().strftime("%Y-%m")
        number = 2
        while conn.execute("SELECT 1 FROM reading_cycles WHERE group_id=? AND cycle_key=?", (group_id, f"{month}-{number}")).fetchone():
            number += 1
        cycle_key = f"{month}-{number}"
    if conn.execute(
        "SELECT 1 FROM reading_cycles WHERE group_id=? AND cycle_key=?",
        (group_id, cycle_key),
    ).fetchone():
        raise HTTPException(status_code=409, detail="Já existe um livro definido para este ciclo.")
    try:
        if payload.book_id is None:
            book, preview = choose_book(conn, group_id)
            selection_reason = preview.reason + " Livro escolhido automaticamente pelo sistema."
        else:
            preview = preview_selection(conn, group_id, candidate_limit=None)
            if preview.no_catalog_books or not preview.candidates:
                raise ValueError("Não há livros elegíveis para este ciclo.")
            book = next((item for item in preview.candidates if item["id"] == payload.book_id), None)
            if not book:
                raise ValueError(
                    "O livro escolhido não está entre as opções elegíveis deste ciclo. Sorteie outra sugestão ou escolha um dos livros disponíveis."
                )
            selection_reason = preview.reason + " Livro definido manualmente pelo host."
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    theme_id = preview.theme["id"] if preview.theme else None
    cur = conn.execute(
        """
        INSERT INTO reading_cycles(group_id, cycle_key, theme_id, selected_book_id, reread_required, selection_reason)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (group_id, cycle_key, theme_id, book["id"], int(preview.reread_required), selection_reason),
    )
    cycle_id = cur.lastrowid
    members = conn.execute("SELECT user_id FROM group_members WHERE group_id=?", (group_id,)).fetchall()
    conn.executemany(
        "INSERT OR IGNORE INTO reading_progress(cycle_id, user_id, current_page) VALUES (?, ?, 0)",
        [(cycle_id, row["user_id"]) for row in members],
    )
    cycle = conn.execute("SELECT * FROM reading_cycles WHERE id=?", (cycle_id,)).fetchone()
    return _cycle_payload(conn, cycle)


@router.post("/{group_id}/cycles/{cycle_id}/close")
def close_cycle(
    group_id: int,
    cycle_id: int,
    user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    with conn:
        if not conn.in_transaction:
            conn.execute("BEGIN IMMEDIATE")
        _require_host(conn, group_id, user["id"])
        current = _current_cycle(conn, group_id)
        if not current or current["id"] != cycle_id:
            raise HTTPException(status_code=409, detail="A leitura atual mudou. Atualize o clube antes de encerrá-la.")
        if not current["closed_at"]:
            conn.execute(
                "UPDATE reading_cycles SET closed_at=CURRENT_TIMESTAMP WHERE id=?",
                (cycle_id,),
            )
            current = conn.execute("SELECT * FROM reading_cycles WHERE id=?", (cycle_id,)).fetchone()
        return _cycle_payload(conn, current)


@router.put("/{group_id}/progress")
def update_progress(
    group_id: int,
    payload: ProgressInput,
    user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    with conn:
        if not conn.in_transaction:
            conn.execute("BEGIN IMMEDIATE")
        _require_member(conn, group_id, user["id"])
        return _update_progress(conn, group_id, payload, user)


def _update_progress(
    conn: sqlite3.Connection, group_id: int, payload: ProgressInput, user: sqlite3.Row
) -> dict:
    cycle = _current_cycle(conn, group_id)
    if not cycle:
        raise HTTPException(status_code=409, detail="O clube ainda não possui um livro no ciclo atual.")
    if payload.cycle_id is not None and payload.cycle_id != cycle["id"]:
        raise HTTPException(status_code=409, detail="A leitura atual mudou. Atualize o clube antes de salvar seu progresso.")
    if cycle["closed_at"]:
        raise HTTPException(status_code=409, detail="Esta leitura já foi encerrada pelo organizador.")
    book = conn.execute("SELECT page_count FROM books WHERE id=?", (cycle["selected_book_id"],)).fetchone()
    if payload.current_page > book["page_count"]:
        raise HTTPException(status_code=422, detail=f"O livro possui {book['page_count']} páginas.")
    completed_now = False
    with conn:
        conn.execute(
            """
            INSERT INTO reading_progress(cycle_id, user_id, current_page, updated_at)
            VALUES (?, ?, ?, STRFTIME('%Y-%m-%d %H:%M:%f', 'now'))
            ON CONFLICT(cycle_id, user_id)
            DO UPDATE SET current_page=excluded.current_page,
                          updated_at=CASE
                              WHEN reading_progress.current_page <> excluded.current_page
                              THEN STRFTIME('%Y-%m-%d %H:%M:%f', 'now')
                              ELSE reading_progress.updated_at
                          END
            """,
            (cycle["id"], user["id"], payload.current_page),
        )
        if payload.current_page == book["page_count"]:
            inserted = conn.execute(
                """
                INSERT OR IGNORE INTO user_read_books(user_id, book_id, finished_at)
                VALUES (?, ?, DATE('now'))
                """,
                (user["id"], cycle["selected_book_id"]),
            )
            completed_now = inserted.rowcount == 1
    result = _cycle_payload(conn, cycle)
    result["completed_now"] = completed_now
    return result

