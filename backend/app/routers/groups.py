from __future__ import annotations

import secrets
import sqlite3
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from ..db import get_db
from ..deps import current_user
from ..schemas import CycleSelectInput, GroupCreateInput, GroupJoinInput, GroupMessageInput, ProgressInput
from ..services.selection import choose_book, preview_selection
from .group_helpers import (
    _current_cycle, _cycle_can_advance, _cycle_payload, _group_detail,
    _membership, _require_group_host, _require_host, _require_member,
)


router = APIRouter(prefix="/api/groups", tags=["groups"])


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


@router.get("/{group_id}/messages")
def group_messages(
    group_id: int,
    after_id: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=100),
    user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> list[dict]:
    _require_member(conn, group_id, user["id"])
    if after_id:
        rows = conn.execute("""
            SELECT m.id, m.user_id, u.name AS author, m.content, m.created_at
            FROM group_messages m JOIN users u ON u.id=m.user_id
            WHERE m.group_id=? AND m.id>? ORDER BY m.id ASC LIMIT ?
        """, (group_id, after_id, limit)).fetchall()
    else:
        rows = conn.execute("""
            SELECT m.id, m.user_id, u.name AS author, m.content, m.created_at
            FROM group_messages m JOIN users u ON u.id=m.user_id
            WHERE m.group_id=? ORDER BY m.id DESC LIMIT ?
        """, (group_id, limit)).fetchall()[::-1]
    return [dict(row) for row in rows]


@router.post("/{group_id}/messages", status_code=status.HTTP_201_CREATED)
def post_group_message(
    group_id: int,
    payload: GroupMessageInput,
    user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    _require_member(conn, group_id, user["id"])
    content = payload.content.strip()
    if not content:
        raise HTTPException(status_code=422, detail="Escreva uma mensagem antes de enviar.")
    cursor = conn.execute(
        "INSERT INTO group_messages(group_id, user_id, content) VALUES (?, ?, ?)",
        (group_id, user["id"], content),
    )
    conn.commit()
    row = conn.execute("""
        SELECT m.id, m.user_id, u.name AS author, m.content, m.created_at
        FROM group_messages m JOIN users u ON u.id=m.user_id WHERE m.id=?
    """, (cursor.lastrowid,)).fetchone()
    return dict(row)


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

