from __future__ import annotations

import secrets
import sqlite3
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from ..config import EVENT_TIMEZONE
from ..db import get_db
from ..deps import current_user
from ..schemas import (
    CycleReviewInput, CycleSelectInput, GroupChatSettingsInput, GroupCreateInput, GroupEventInput, GroupFixedThemesInput,
    GroupEventResponseInput, GroupJoinInput, GroupMemberMuteInput, GroupMessageInput,
    GroupPollInput, GroupPollVoteInput, ProgressInput,
)
from ..services.selection import choose_book, fixed_themes, preview_selection
from .group_helpers import (
    _current_cycle, _cycle_can_advance, _cycle_has_ended, _cycle_payload, _group_detail,
    _membership, _require_group_host, _require_host, _require_member,
)


router = APIRouter(prefix="/api/groups", tags=["groups"])
MAX_MESSAGE_ID = (1 << 63) - 1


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
    return [
        {**dict(row), "fixed_themes": fixed_themes(conn, row["id"]) if row["theme_mode"] == "fixed" else []}
        for row in rows
    ]


def _validate_fixed_themes(conn: sqlite3.Connection, theme_ids: list[int]) -> None:
    if not theme_ids or len(set(theme_ids)) != len(theme_ids):
        raise HTTPException(status_code=422, detail="Escolha pelo menos um tema válido, sem repetições.")
    valid_ids = {row["id"] for row in conn.execute("SELECT id FROM themes")}
    if not set(theme_ids) <= valid_ids:
        raise HTTPException(status_code=422, detail="Escolha apenas temas válidos para o clube.")


@router.post("", status_code=status.HTTP_201_CREATED)
def create_group(
    payload: GroupCreateInput,
    user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    theme_ids = []
    if payload.theme_mode == "fixed":
        if payload.fixed_theme_ids is not None and payload.fixed_theme_id is not None:
            raise HTTPException(status_code=422, detail="Informe uma única forma de selecionar os temas.")
        theme_ids = payload.fixed_theme_ids if payload.fixed_theme_ids is not None else (
            [payload.fixed_theme_id] if payload.fixed_theme_id is not None else []
        )
    with conn:
        if not conn.in_transaction:
            conn.execute("BEGIN IMMEDIATE")
        if payload.theme_mode == "fixed":
            _validate_fixed_themes(conn, theme_ids)
        invite_code = secrets.token_hex(8).upper()
        cur = conn.execute(
            """
            INSERT INTO reading_groups(name, description, host_user_id, visibility, theme_mode, fixed_theme_id, invite_code)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload.name.strip(), payload.description.strip(), user["id"], payload.visibility,
                payload.theme_mode, theme_ids[0] if theme_ids else None, invite_code,
            ),
        )
        group_id = cur.lastrowid
        conn.executemany(
            "INSERT INTO group_fixed_themes(group_id, theme_id) VALUES (?, ?)",
            [(group_id, theme_id) for theme_id in theme_ids],
        )
        conn.execute(
            "INSERT INTO group_members(group_id, user_id, role) VALUES (?, ?, 'host')",
            (group_id, user["id"]),
        )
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


@router.get("/{group_id}/members/{member_id}/profile")
def group_member_profile(
    group_id: int,
    member_id: int,
    user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    _require_member(conn, group_id, user["id"])
    member = conn.execute(
        """SELECT u.id, u.name, gm.role, gm.joined_at
           FROM group_members gm JOIN users u ON u.id=gm.user_id
           WHERE gm.group_id=? AND gm.user_id=?""",
        (group_id, member_id),
    ).fetchone()
    if not member:
        raise HTTPException(status_code=404, detail="A pessoa não pertence a este clube.")
    themes = [
        dict(row)
        for row in conn.execute(
            """SELECT t.id, t.name
               FROM user_theme_preferences p JOIN themes t ON t.id=p.theme_id
               WHERE p.user_id=? ORDER BY t.name""",
            (member_id,),
        ).fetchall()
    ]
    read_books = []
    for row in conn.execute(
        """SELECT b.id, b.title, b.author, b.page_count, b.cover_url, urb.finished_at,
                  GROUP_CONCAT(DISTINCT t.name) AS themes
           FROM user_read_books urb
           JOIN books b ON b.id=urb.book_id
           LEFT JOIN book_themes bt ON bt.book_id=b.id
           LEFT JOIN themes t ON t.id=bt.theme_id
           WHERE urb.user_id=?
           GROUP BY b.id, urb.finished_at
           ORDER BY COALESCE(urb.finished_at, '') DESC, b.title""",
        (member_id,),
    ).fetchall():
        book = dict(row)
        book["themes"] = book["themes"].split(",") if book["themes"] else []
        read_books.append(book)
    return {**dict(member), "themes": themes, "read_books": read_books}


@router.put("/{group_id}/fixed-themes")
def update_fixed_themes(
    group_id: int,
    payload: GroupFixedThemesInput,
    user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    with conn:
        if not conn.in_transaction:
            conn.execute("BEGIN IMMEDIATE")
        group = _require_group_host(conn, group_id, user["id"])
        if group["theme_mode"] != "fixed":
            raise HTTPException(status_code=409, detail="Este clube não usa temas fixos.")
        _validate_fixed_themes(conn, payload.fixed_theme_ids)
        conn.execute("UPDATE reading_groups SET fixed_theme_id=? WHERE id=?", (payload.fixed_theme_ids[0], group_id))
        conn.execute("DELETE FROM group_fixed_themes WHERE group_id=?", (group_id,))
        conn.executemany(
            "INSERT INTO group_fixed_themes(group_id, theme_id) VALUES (?, ?)",
            [(group_id, theme_id) for theme_id in payload.fixed_theme_ids],
        )
        return _group_detail(conn, group_id, user["id"])


@router.get("/{group_id}/messages")
def group_messages(
    group_id: int,
    after_id: int = Query(default=0, ge=0, le=MAX_MESSAGE_ID),
    before_id: int | None = Query(default=None, gt=0, le=MAX_MESSAGE_ID),
    limit: int = Query(default=100, ge=1, le=100),
    user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> list[dict]:
    _require_member(conn, group_id, user["id"])
    if after_id and before_id is not None:
        raise HTTPException(status_code=422, detail="Use apenas um cursor para consultar mensagens.")
    if after_id:
        rows = conn.execute("""
            SELECT m.id, m.user_id, u.name AS author, m.content, m.created_at, p.id AS poll_id
            FROM group_messages m JOIN users u ON u.id=m.user_id
            LEFT JOIN group_polls p ON p.message_id=m.id
            WHERE m.group_id=? AND m.id>? ORDER BY m.id ASC LIMIT ?
        """, (group_id, after_id, limit)).fetchall()
    else:
        newest_id = before_id - 1 if before_id is not None else MAX_MESSAGE_ID
        rows = conn.execute("""
            SELECT m.id, m.user_id, u.name AS author, m.content, m.created_at, p.id AS poll_id
            FROM group_messages m JOIN users u ON u.id=m.user_id
            LEFT JOIN group_polls p ON p.message_id=m.id
            WHERE m.group_id=? AND m.id<=? ORDER BY m.id DESC LIMIT ?
        """, (group_id, newest_id, limit)).fetchall()[::-1]
    return [dict(row) for row in rows]


@router.post("/{group_id}/messages", status_code=status.HTTP_201_CREATED)
def post_group_message(
    group_id: int,
    payload: GroupMessageInput,
    user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    with conn:
        if not conn.in_transaction:
            conn.execute("BEGIN IMMEDIATE")
        member = _require_member(conn, group_id, user["id"])
        content = payload.content.strip()
        if not content:
            raise HTTPException(status_code=422, detail="Escreva uma mensagem antes de enviar.")
        group = conn.execute("SELECT chat_enabled FROM reading_groups WHERE id=?", (group_id,)).fetchone()
        if not group["chat_enabled"] and member["role"] != "host":
            raise HTTPException(status_code=403, detail="O chat está desativado. Apenas o organizador pode enviar mensagens.")
        if member["chat_muted"]:
            raise HTTPException(status_code=403, detail="Você foi silenciado pelo organizador.")
        cursor = conn.execute(
            "INSERT INTO group_messages(group_id, user_id, content) VALUES (?, ?, ?)",
            (group_id, user["id"], content),
        )
    row = conn.execute("""
        SELECT m.id, m.user_id, u.name AS author, m.content, m.created_at
        FROM group_messages m JOIN users u ON u.id=m.user_id WHERE m.id=?
    """, (cursor.lastrowid,)).fetchone()
    return dict(row)


def _poll_payload(conn: sqlite3.Connection, poll: sqlite3.Row, user_id: int) -> dict:
    options = []
    for option in conn.execute(
        "SELECT id, text FROM group_poll_options WHERE poll_id=? ORDER BY id", (poll["id"],)
    ).fetchall():
        voters = conn.execute(
            """SELECT u.id, u.name FROM group_poll_votes v JOIN users u ON u.id=v.user_id
               WHERE v.option_id=? ORDER BY u.name, u.id""", (option["id"],)
        ).fetchall()
        options.append({
            "id": option["id"], "text": option["text"],
            "voters": [dict(voter) for voter in voters],
            "selected": any(voter["id"] == user_id for voter in voters),
        })
    return {"id": poll["id"], "message_id": poll["message_id"], "multiple": bool(poll["multiple"]), "options": options}


@router.get("/{group_id}/polls")
def group_polls(
    group_id: int,
    message_ids: list[int] | None = Query(default=None, max_length=100),
    user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> list[dict]:
    _require_member(conn, group_id, user["id"])
    if message_ids:
        if any(not 0 < message_id <= MAX_MESSAGE_ID for message_id in message_ids):
            raise HTTPException(status_code=422, detail="Informe identificadores válidos de mensagens.")
        placeholders = ",".join("?" for _ in message_ids)
        polls = conn.execute(
            f"SELECT * FROM group_polls WHERE group_id=? AND message_id IN ({placeholders}) ORDER BY id DESC",
            (group_id, *message_ids),
        ).fetchall()
    else:
        polls = conn.execute(
            "SELECT * FROM group_polls WHERE group_id=? ORDER BY id DESC LIMIT 100", (group_id,)
        ).fetchall()
    return [_poll_payload(conn, poll, user["id"]) for poll in polls]


@router.post("/{group_id}/polls", status_code=status.HTTP_201_CREATED)
def create_group_poll(
    group_id: int,
    payload: GroupPollInput,
    user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    with conn:
        if not conn.in_transaction:
            conn.execute("BEGIN IMMEDIATE")
        _require_group_host(conn, group_id, user["id"])
        message_id = conn.execute(
            "INSERT INTO group_messages(group_id, user_id, content) VALUES (?, ?, ?)",
            (group_id, user["id"], payload.question),
        ).lastrowid
        poll_id = conn.execute(
            "INSERT INTO group_polls(group_id, message_id, multiple) VALUES (?, ?, ?)",
            (group_id, message_id, int(payload.multiple)),
        ).lastrowid
        conn.executemany(
            "INSERT INTO group_poll_options(poll_id, text) VALUES (?, ?)",
            [(poll_id, option) for option in payload.options],
        )
        poll = conn.execute("SELECT * FROM group_polls WHERE id=?", (poll_id,)).fetchone()
        return _poll_payload(conn, poll, user["id"])


@router.put("/{group_id}/polls/{poll_id}/vote")
def vote_group_poll(
    group_id: int,
    poll_id: int,
    payload: GroupPollVoteInput,
    user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    with conn:
        if not conn.in_transaction:
            conn.execute("BEGIN IMMEDIATE")
        _require_member(conn, group_id, user["id"])
        poll = conn.execute("SELECT * FROM group_polls WHERE id=? AND group_id=?", (poll_id, group_id)).fetchone()
        if not poll:
            raise HTTPException(status_code=404, detail="Enquete não encontrada neste clube.")
        selected = set(payload.option_ids)
        if len(selected) != len(payload.option_ids) or (not poll["multiple"] and len(selected) > 1):
            raise HTTPException(status_code=422, detail="Seleção de opções inválida.")
        valid = {row["id"] for row in conn.execute("SELECT id FROM group_poll_options WHERE poll_id=?", (poll_id,))}
        if not selected <= valid:
            raise HTTPException(status_code=422, detail="Opção não pertence a esta enquete.")
        conn.execute("DELETE FROM group_poll_votes WHERE poll_id=? AND user_id=?", (poll_id, user["id"]))
        conn.executemany(
            "INSERT INTO group_poll_votes(poll_id, option_id, group_id, user_id) VALUES (?, ?, ?, ?)",
            [(poll_id, option_id, group_id, user["id"]) for option_id in selected],
        )
        return _poll_payload(conn, poll, user["id"])


def _event_start(starts_at: datetime, time_zone: str | None) -> datetime:
    return starts_at.replace(tzinfo=ZoneInfo(time_zone or EVENT_TIMEZONE)).astimezone(UTC)


def _event_payload(conn: sqlite3.Connection, event: sqlite3.Row, user_id: int) -> dict:
    responses = {"going": [], "not_going": [], "maybe": []}
    mine = None
    for row in conn.execute(
        """SELECT r.response, u.id, u.name FROM group_event_responses r JOIN users u ON u.id=r.user_id
           WHERE r.event_id=? ORDER BY u.name, u.id""", (event["id"],)
    ):
        responses[row["response"]].append({"id": row["id"], "name": row["name"]})
        if row["id"] == user_id:
            mine = row["response"]
    book = conn.execute(
        "SELECT b.title FROM reading_cycles c JOIN books b ON b.id=c.selected_book_id WHERE c.id=?",
        (event["cycle_id"],),
    ).fetchone() if event["cycle_id"] else None
    return {
        **dict(event),
        "starts_at_utc": _event_start(datetime.fromisoformat(event["starts_at"]), event["time_zone"]).isoformat(),
        "book_title": book["title"] if book else None,
        "my_response": mine,
        "responses": responses,
    }


def _event_values(conn: sqlite3.Connection, group_id: int, payload: GroupEventInput, *, updating: bool = False) -> tuple:
    if payload.time_zone:
        local = _event_start(payload.starts_at, payload.time_zone).astimezone(ZoneInfo(payload.time_zone))
        if local.replace(tzinfo=None) != payload.starts_at:
            raise HTTPException(status_code=422, detail="O horário escolhido não existe neste fuso.")
    if (updating or payload.time_zone) and _event_start(payload.starts_at, payload.time_zone) <= datetime.now(UTC):
        raise HTTPException(status_code=422, detail="Marque o evento para uma data e hora futuras.")
    if payload.cycle_id and not conn.execute(
        "SELECT 1 FROM reading_cycles WHERE id=? AND group_id=?", (payload.cycle_id, group_id),
    ).fetchone():
        raise HTTPException(status_code=422, detail="Selecione um ciclo de leitura deste clube.")
    return (
        payload.title, payload.description, payload.starts_at.isoformat(timespec="minutes"),
        payload.time_zone, payload.cycle_id, payload.location.strip(), payload.duration_minutes,
    )


def _require_event(conn: sqlite3.Connection, group_id: int, event_id: int) -> sqlite3.Row:
    event = conn.execute("SELECT * FROM group_events WHERE id=? AND group_id=?", (event_id, group_id)).fetchone()
    if event is None:
        raise HTTPException(status_code=404, detail="Evento não encontrado neste clube.")
    return event


@router.get("/events/upcoming")
def upcoming_events(
    user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> list[dict]:
    now = datetime.now(UTC)
    rows = conn.execute(
        """SELECT e.id, e.group_id, e.title, e.starts_at, e.time_zone, g.name AS group_name
           FROM group_members m JOIN group_events e ON e.group_id=m.group_id
           JOIN reading_groups g ON g.id=e.group_id
           WHERE m.user_id=? AND e.canceled_at IS NULL AND e.starts_at>=?""",
        (user["id"], (now - timedelta(days=1)).isoformat(timespec="minutes")[:16]),
    )
    upcoming = []
    for row in rows:
        starts_at = _event_start(datetime.fromisoformat(row["starts_at"]), row["time_zone"])
        if starts_at > now:
            upcoming.append({**dict(row), "starts_at": starts_at.isoformat()})
    return sorted(upcoming, key=lambda event: (event["starts_at"], event["id"]))[:5]


@router.get("/{group_id}/events")
def group_events(
    group_id: int,
    user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> list[dict]:
    _require_member(conn, group_id, user["id"])
    rows = conn.execute("SELECT * FROM group_events WHERE group_id=? ORDER BY starts_at, id", (group_id,)).fetchall()
    return [_event_payload(conn, event, user["id"]) for event in rows]


@router.post("/{group_id}/events", status_code=status.HTTP_201_CREATED)
def create_group_event(
    group_id: int,
    payload: GroupEventInput,
    user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    with conn:
        if not conn.in_transaction:
            conn.execute("BEGIN IMMEDIATE")
        _require_group_host(conn, group_id, user["id"])
        event_id = conn.execute(
            """INSERT INTO group_events(group_id, title, description, starts_at, time_zone, cycle_id, location, duration_minutes)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (group_id, *_event_values(conn, group_id, payload)),
        ).lastrowid
        event = conn.execute("SELECT * FROM group_events WHERE id=?", (event_id,)).fetchone()
        return _event_payload(conn, event, user["id"])


@router.put("/{group_id}/events/{event_id}")
def update_group_event(
    group_id: int,
    event_id: int,
    payload: GroupEventInput,
    user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    with conn:
        if not conn.in_transaction:
            conn.execute("BEGIN IMMEDIATE")
        _require_group_host(conn, group_id, user["id"])
        event = _require_event(conn, group_id, event_id)
        if event["canceled_at"] or _event_start(datetime.fromisoformat(event["starts_at"]), event["time_zone"]) <= datetime.now(UTC):
            raise HTTPException(status_code=409, detail="O evento já aconteceu ou foi cancelado.")
        conn.execute(
            """UPDATE group_events SET title=?, description=?, starts_at=?, time_zone=?, cycle_id=?, location=?, duration_minutes=?
               WHERE id=? AND group_id=?""",
            (*_event_values(conn, group_id, payload, updating=True), event_id, group_id),
        )
        return _event_payload(conn, _require_event(conn, group_id, event_id), user["id"])


@router.post("/{group_id}/events/{event_id}/cancel")
def cancel_group_event(
    group_id: int,
    event_id: int,
    user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    with conn:
        if not conn.in_transaction:
            conn.execute("BEGIN IMMEDIATE")
        _require_group_host(conn, group_id, user["id"])
        event = _require_event(conn, group_id, event_id)
        if event["canceled_at"]:
            return _event_payload(conn, event, user["id"])
        if _event_start(datetime.fromisoformat(event["starts_at"]), event["time_zone"]) <= datetime.now(UTC):
            raise HTTPException(status_code=409, detail="O evento já aconteceu.")
        conn.execute("UPDATE group_events SET canceled_at=? WHERE id=?", (datetime.now(UTC).isoformat(), event_id))
        return _event_payload(conn, _require_event(conn, group_id, event_id), user["id"])


@router.put("/{group_id}/events/{event_id}/response")
def respond_group_event(
    group_id: int,
    event_id: int,
    payload: GroupEventResponseInput,
    user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    with conn:
        if not conn.in_transaction:
            conn.execute("BEGIN IMMEDIATE")
        _require_member(conn, group_id, user["id"])
        event = _require_event(conn, group_id, event_id)
        if event["canceled_at"]:
            raise HTTPException(status_code=409, detail="Este evento foi cancelado.")
        conn.execute(
            """INSERT INTO group_event_responses(event_id, group_id, user_id, response) VALUES (?, ?, ?, ?)
               ON CONFLICT(event_id, user_id) DO UPDATE SET response=excluded.response""",
            (event_id, group_id, user["id"], payload.response),
        )
        return _event_payload(conn, event, user["id"])


@router.put("/{group_id}/chat")
def update_chat_settings(
    group_id: int,
    payload: GroupChatSettingsInput,
    user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    with conn:
        if not conn.in_transaction:
            conn.execute("BEGIN IMMEDIATE")
        _require_group_host(conn, group_id, user["id"])
        conn.execute("UPDATE reading_groups SET chat_enabled=? WHERE id=?", (int(payload.enabled), group_id))
        return _group_detail(conn, group_id, user["id"])


@router.put("/{group_id}/members/{member_id}/chat-mute")
def update_member_chat_mute(
    group_id: int,
    member_id: int,
    payload: GroupMemberMuteInput,
    user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    with conn:
        if not conn.in_transaction:
            conn.execute("BEGIN IMMEDIATE")
        group = _require_group_host(conn, group_id, user["id"])
        member = _membership(conn, group_id, member_id)
        if not member:
            raise HTTPException(status_code=404, detail="Membro não encontrado neste clube.")
        if member["role"] == "host" or member_id == group["host_user_id"]:
            raise HTTPException(status_code=409, detail="O organizador não pode ser silenciado.")
        conn.execute("UPDATE group_members SET chat_muted=? WHERE group_id=? AND user_id=?", (int(payload.muted), group_id, member_id))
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
            INSERT INTO reading_progress(cycle_id, user_id, current_page, updated_at, completed_at)
            VALUES (?, ?, ?, STRFTIME('%Y-%m-%d %H:%M:%f', 'now'),
                    CASE WHEN ? THEN CURRENT_TIMESTAMP END)
            ON CONFLICT(cycle_id, user_id)
            DO UPDATE SET current_page=excluded.current_page,
                          completed_at=COALESCE(reading_progress.completed_at, excluded.completed_at),
                          updated_at=CASE
                              WHEN reading_progress.current_page <> excluded.current_page
                              THEN STRFTIME('%Y-%m-%d %H:%M:%f', 'now')
                              ELSE reading_progress.updated_at
                          END
            """,
            (cycle["id"], user["id"], payload.current_page, payload.current_page == book["page_count"]),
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


@router.put("/{group_id}/cycles/{cycle_id}/review")
def save_cycle_review(
    group_id: int,
    cycle_id: int,
    payload: CycleReviewInput,
    user: sqlite3.Row = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    with conn:
        if not conn.in_transaction:
            conn.execute("BEGIN IMMEDIATE")
        _require_member(conn, group_id, user["id"])
        cycle = conn.execute(
            "SELECT * FROM reading_cycles WHERE id=? AND group_id=?", (cycle_id, group_id)
        ).fetchone()
        if not cycle:
            raise HTTPException(status_code=404, detail="Leitura não encontrada neste clube.")
        completed = conn.execute(
            "SELECT completed_at FROM reading_progress WHERE cycle_id=? AND user_id=?",
            (cycle_id, user["id"]),
        ).fetchone()
        if not _cycle_has_ended(conn, cycle) and not (completed and completed["completed_at"]):
            raise HTTPException(status_code=409, detail="Conclua a leitura ou aguarde o encerramento do ciclo para avaliar.")
        conn.execute(
            """INSERT INTO cycle_reviews(cycle_id, user_id, rating, review_text)
               VALUES (?, ?, ?, ?)
               ON CONFLICT(cycle_id, user_id) DO UPDATE SET
               rating=excluded.rating, review_text=excluded.review_text, updated_at=CURRENT_TIMESTAMP""",
            (cycle_id, user["id"], payload.rating, payload.review_text),
        )
        return _cycle_payload(conn, cycle)

