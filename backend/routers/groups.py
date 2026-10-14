from __future__ import annotations

import secrets
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status

from ..core.database import DatabaseConnection, get_db
from ..core.dependencies import current_user
from ..schemas.schemas import CycleSelectInput, GroupCreateInput, GroupJoinInput, ProgressInput
from ..services.selection import choose_book, preview_selection


router = APIRouter(prefix="/api/groups", tags=["groups"])


def _membership(conn: DatabaseConnection, group_id: int, user_id: int) -> dict | None:
    return conn.execute(
        "SELECT * FROM group_members WHERE group_id=? AND user_id=?",
        (group_id, user_id),
    ).fetchone()


def _require_member(conn: DatabaseConnection, group_id: int, user_id: int) -> dict:
    member = _membership(conn, group_id, user_id)
    if not member:
        raise HTTPException(status_code=403, detail="Entre no clube para acessar esta área.")
    return member


def _require_host(conn: DatabaseConnection, group_id: int, user_id: int) -> None:
    member = _require_member(conn, group_id, user_id)
    if member["role"] != "host":
        raise HTTPException(status_code=403, detail="Apenas o host pode definir o próximo livro.")


def _cycle_payload(conn: DatabaseConnection, cycle: dict) -> dict:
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
        ORDER BY CASE gm.role WHEN 'host' THEN 0 ELSE 1 END, u.name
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
        "progress": progress,
    }


def _group_detail(conn: DatabaseConnection, group_id: int, user_id: int) -> dict:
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
        "SELECT * FROM reading_cycles WHERE group_id=? ORDER BY cycle_key DESC, id DESC",
        (group_id,),
    ).fetchall()
    current_key = datetime.now().strftime("%Y-%m")
    current_cycle = next((cycle for cycle in cycles if cycle["cycle_key"] == current_key), None)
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
    user: dict = Depends(current_user),
    conn: DatabaseConnection = Depends(get_db),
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
        GROUP BY g.id, g.name, g.description, g.visibility, g.theme_mode,
                 t.name, gm_me.role, gm_me.user_id, g.created_at
        ORDER BY CASE WHEN gm_me.user_id IS NOT NULL THEN 0 ELSE 1 END, g.created_at DESC
        """,
        (user["id"],),
    ).fetchall()
    return [dict(row) for row in rows]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_group(
    payload: GroupCreateInput,
    user: dict = Depends(current_user),
    conn: DatabaseConnection = Depends(get_db),
) -> dict:
    if payload.theme_mode == "fixed":
        if not payload.fixed_theme_id or not conn.execute("SELECT 1 FROM themes WHERE id=?", (payload.fixed_theme_id,)).fetchone():
            raise HTTPException(status_code=422, detail="Escolha um tema válido para o clube de tema fixo.")
    else:
        payload.fixed_theme_id = None

    invite_code = secrets.token_hex(4).upper()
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
    user: dict = Depends(current_user),
    conn: DatabaseConnection = Depends(get_db),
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
    user: dict = Depends(current_user),
    conn: DatabaseConnection = Depends(get_db),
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
    user: dict = Depends(current_user),
    conn: DatabaseConnection = Depends(get_db),
) -> dict:
    return _group_detail(conn, group_id, user["id"])


@router.get("/{group_id}/selection-preview")
def selection_preview(
    group_id: int,
    user: dict = Depends(current_user),
    conn: DatabaseConnection = Depends(get_db),
) -> dict:
    _require_host(conn, group_id, user["id"])
    try:
        return preview_selection(conn, group_id, candidate_limit=None).to_dict()
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/{group_id}/cycles", status_code=status.HTTP_201_CREATED)
def select_cycle(
    group_id: int,
    payload: CycleSelectInput,
    user: dict = Depends(current_user),
    conn: DatabaseConnection = Depends(get_db),
) -> dict:
    _require_host(conn, group_id, user["id"])
    cycle_key = payload.cycle_key or datetime.now().strftime("%Y-%m")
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
                    "O livro escolhido não está entre as opções elegíveis deste ciclo. Recalcule a prévia e escolha um dos livros disponíveis."
                )
            selection_reason = preview.reason + " Livro definido manualmente pelo host."
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    theme_id = preview.theme["id"] if preview.theme else None
    host_membership = _membership(conn, group_id, user["id"])
    draw = conn.execute(
        """
        INSERT INTO Draw(club_id, requested_by_member, draw_status, drawn_book_id, draw_notes)
        VALUES (?, ?, 'SUCCESS', ?, ?)
        """,
        (group_id, host_membership["id"], book["id"], selection_reason[:255]),
    )
    cur = conn.execute(
        """
        INSERT INTO reading_cycles
            (group_id, cycle_key, theme_id, selected_book_id, reread_required, selection_reason, draw_id)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            group_id,
            cycle_key,
            theme_id,
            book["id"],
            int(preview.reread_required),
            selection_reason,
            draw.lastrowid,
        ),
    )
    cycle_id = cur.lastrowid
    members = conn.execute("SELECT user_id FROM group_members WHERE group_id=?", (group_id,)).fetchall()
    conn.executemany(
        "INSERT IGNORE INTO reading_progress(cycle_id, user_id, current_page) VALUES (?, ?, 0)",
        [(cycle_id, row["user_id"]) for row in members],
    )
    active_members = conn.execute(
        "SELECT id FROM group_members WHERE group_id=?",
        (group_id,),
    ).fetchall()
    conn.executemany(
        "INSERT IGNORE INTO Reading_Confirmation(readingCycle_id, clubMember_id) VALUES (?, ?)",
        [(cycle_id, row["id"]) for row in active_members],
    )
    conn.commit()
    cycle = conn.execute("SELECT * FROM reading_cycles WHERE id=?", (cycle_id,)).fetchone()
    return _cycle_payload(conn, cycle)


@router.put("/{group_id}/progress")
def update_progress(
    group_id: int,
    payload: ProgressInput,
    user: dict = Depends(current_user),
    conn: DatabaseConnection = Depends(get_db),
) -> dict:
    _require_member(conn, group_id, user["id"])
    cycle_key = datetime.now().strftime("%Y-%m")
    cycle = conn.execute(
        "SELECT * FROM reading_cycles WHERE group_id=? AND cycle_key=? ORDER BY id DESC LIMIT 1",
        (group_id, cycle_key),
    ).fetchone()
    if not cycle:
        raise HTTPException(status_code=409, detail="O clube ainda não possui um livro no ciclo atual.")
    book = conn.execute("SELECT page_count FROM books WHERE id=?", (cycle["selected_book_id"],)).fetchone()
    if payload.current_page > book["page_count"]:
        raise HTTPException(status_code=422, detail=f"O livro possui {book['page_count']} páginas.")
    conn.execute(
        """
        INSERT INTO reading_progress(cycle_id, user_id, current_page, updated_at)
        VALUES (?, ?, ?, CURRENT_TIMESTAMP)
        ON DUPLICATE KEY UPDATE current_page=VALUES(current_page), updated_at=CURRENT_TIMESTAMP
        """,
        (cycle["id"], user["id"], payload.current_page),
    )
    conn.commit()
    return _cycle_payload(conn, cycle)
