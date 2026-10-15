from __future__ import annotations

import secrets
import sqlite3
import httpx
from dataclasses import asdict, dataclass

from .book_import import persist_open_library_book
from .open_library import search_open_library


@dataclass
class SelectionPreview:
    theme: dict | None
    eligible_total: int
    unread_total: int
    reread_required: bool
    no_catalog_books: bool
    candidates: list[dict]
    reason: str

    def to_dict(self) -> dict:
        return asdict(self)


def _book_dict(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "title": row["title"],
        "author": row["author"],
        "page_count": row["page_count"],
        "cover_url": row["cover_url"],
    }


def resolve_theme(conn: sqlite3.Connection, group: sqlite3.Row) -> tuple[dict | None, str]:
    mode = group["theme_mode"]
    if mode == "free":
        return None, "Tema livre: todos os livros disponíveis participam do cálculo."

    if mode == "fixed":
        theme = conn.execute("SELECT id, name FROM themes WHERE id=?", (group["fixed_theme_id"],)).fetchone()
        return (dict(theme) if theme else None), "Tema fixo definido pelo host."

    theme = conn.execute(
        """
        SELECT t.id, t.name,
               COUNT(DISTINCT utp.user_id) AS supporters,
               MAX(rc.created_at) AS last_used
        FROM group_members gm
        JOIN user_theme_preferences utp ON utp.user_id = gm.user_id
        JOIN themes t ON t.id = utp.theme_id
        LEFT JOIN reading_cycles rc ON rc.group_id = gm.group_id AND rc.theme_id = t.id
        WHERE gm.group_id = ?
        GROUP BY t.id, t.name
        ORDER BY
            CASE WHEN MAX(rc.created_at) IS NULL THEN 0 ELSE 1 END ASC,
            MAX(rc.created_at) ASC,
            COUNT(DISTINCT utp.user_id) DESC,
            t.name ASC
        LIMIT 1
        """,
        (group["id"],),
    ).fetchone()
    if theme:
        result = {"id": theme["id"], "name": theme["name"], "supporters": theme["supporters"]}
        return result, f"Tema escolhido entre as preferências dos membros ({theme['supporters']} pessoa(s) gostam dele)."
    return None, "Nenhum membro cadastrou preferências; o cálculo usa tema livre neste ciclo."


def preview_selection(
    conn: sqlite3.Connection,
    group_id: int,
    candidate_limit: int | None = 40,
) -> SelectionPreview:
    group = conn.execute("SELECT * FROM reading_groups WHERE id=?", (group_id,)).fetchone()
    if not group:
        raise ValueError("Grupo não encontrado")

    theme, reason = resolve_theme(conn, group)
    query = theme["name"] if theme else "literatura"
    try:
        for discovered in search_open_library(query, limit=18):
            persist_open_library_book(
                conn,
                discovered,
                extra_theme_names=(theme["name"],) if theme else (),
            )
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        # A seleção continua disponível com os livros locais quando o catálogo público falha.
        pass
    if theme:
        eligible_rows = conn.execute(
            """
            SELECT DISTINCT b.*
            FROM books b
            JOIN book_themes bt ON bt.book_id = b.id
            WHERE bt.theme_id = ?
              AND COALESCE(b.external_source, '') <> 'seed'
            ORDER BY b.title
            """,
            (theme["id"],),
        ).fetchall()
    else:
        eligible_rows = conn.execute(
            "SELECT * FROM books WHERE COALESCE(external_source, '') <> 'seed' ORDER BY title"
        ).fetchall()

    if not eligible_rows:
        return SelectionPreview(theme, 0, 0, False, True, [], reason)

    already_read = {
        row["book_id"]
        for row in conn.execute(
            """
            SELECT DISTINCT urb.book_id
            FROM user_read_books urb
            JOIN group_members gm ON gm.user_id = urb.user_id
            WHERE gm.group_id = ?
            """,
            (group_id,),
        ).fetchall()
    }
    unread = [row for row in eligible_rows if row["id"] not in already_read]
    def visible(rows: list[sqlite3.Row]) -> list[dict]:
        selected = rows if candidate_limit is None else rows[:candidate_limit]
        return [_book_dict(row) for row in selected]

    if unread:
        return SelectionPreview(
            theme=theme,
            eligible_total=len(eligible_rows),
            unread_total=len(unread),
            reread_required=False,
            no_catalog_books=False,
            candidates=visible(unread),
            reason=reason + " Livros já lidos por qualquer membro foram removidos.",
        )

    return SelectionPreview(
        theme=theme,
        eligible_total=len(eligible_rows),
        unread_total=0,
        reread_required=True,
        no_catalog_books=False,
        candidates=visible(eligible_rows),
        reason=reason + " Todos os livros elegíveis já foram lidos por alguém; será necessária uma releitura.",
    )


def choose_book(conn: sqlite3.Connection, group_id: int) -> tuple[dict, SelectionPreview]:
    preview = preview_selection(conn, group_id, candidate_limit=None)
    if preview.no_catalog_books or not preview.candidates:
        raise ValueError("Não encontramos livros disponíveis para este ciclo.")
    return secrets.choice(preview.candidates), preview

