from __future__ import annotations

import logging
import secrets
import sqlite3
from concurrent.futures import ThreadPoolExecutor
import httpx
from dataclasses import asdict, dataclass

from .book_import import persist_open_library_book
from .open_library import search_open_library

logger = logging.getLogger(__name__)


@dataclass
class SelectionPreview:
    theme: dict | None
    themes: list[dict]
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


def fixed_themes(conn: sqlite3.Connection, group_id: int) -> list[dict]:
    rows = conn.execute(
        """SELECT t.id, t.name FROM themes t
           WHERE t.id IN (
               SELECT theme_id FROM group_fixed_themes WHERE group_id=?
               UNION SELECT fixed_theme_id FROM reading_groups WHERE id=? AND theme_mode='fixed'
           )
           ORDER BY t.name, t.id""",
        (group_id, group_id),
    ).fetchall()
    return [dict(row) for row in rows]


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
    return None, "Nenhum membro cadastrou preferências. O cálculo usa tema livre neste ciclo."


def preview_selection(
    conn: sqlite3.Connection,
    group_id: int,
    candidate_limit: int | None = 40,
) -> SelectionPreview:
    group = conn.execute("SELECT * FROM reading_groups WHERE id=?", (group_id,)).fetchone()
    if not group:
        raise ValueError("Grupo não encontrado")

    if group["theme_mode"] == "fixed":
        themes = fixed_themes(conn, group_id)
        if not themes:
            raise ValueError("O clube não possui temas fixos válidos.")
        theme = themes[0] if len(themes) == 1 else None
        reason = "Temas fixos definidos pelo host: " + ", ".join(item["name"] for item in themes) + "."
    else:
        theme, reason = resolve_theme(conn, group)
        themes = [theme] if theme else []
    searches = themes or [None]
    with ThreadPoolExecutor(max_workers=min(4, len(searches))) as executor:
        futures = [
            executor.submit(search_open_library, item["name"] if item else "literatura", limit=18)
            for item in searches
        ]
        for selected_theme, future in zip(searches, futures):
            query = selected_theme["name"] if selected_theme else "literatura"
            try:
                for discovered in future.result():
                    persist_open_library_book(
                        conn,
                        discovered,
                        extra_theme_names=(selected_theme["name"],) if selected_theme else (),
                    )
            except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
                logger.warning("Não foi possível ampliar o catálogo para %s: %s", query, exc)
    if themes:
        placeholders = ",".join("?" for _ in themes)
        eligible_rows = conn.execute(
            f"""
            SELECT DISTINCT b.*
            FROM books b
            JOIN book_themes bt ON bt.book_id = b.id
            WHERE bt.theme_id IN ({placeholders})
              AND COALESCE(b.external_source, '') <> 'seed'
            ORDER BY b.title
            """,
            tuple(item["id"] for item in themes),
        ).fetchall()
    else:
        eligible_rows = conn.execute(
            "SELECT * FROM books WHERE COALESCE(external_source, '') <> 'seed' ORDER BY title"
        ).fetchall()

    if not eligible_rows:
        return SelectionPreview(theme, themes, 0, 0, False, True, [], reason)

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
            themes=themes,
            eligible_total=len(eligible_rows),
            unread_total=len(unread),
            reread_required=False,
            no_catalog_books=False,
            candidates=visible(unread),
            reason=reason + " Livros já lidos por qualquer membro foram removidos.",
        )

    return SelectionPreview(
        theme=theme,
        themes=themes,
        eligible_total=len(eligible_rows),
        unread_total=0,
        reread_required=True,
        no_catalog_books=False,
        candidates=visible(eligible_rows),
        reason=reason + " Todos os livros elegíveis já foram lidos por alguém. Será necessária uma releitura.",
    )


def choose_book(conn: sqlite3.Connection, group_id: int) -> tuple[dict, SelectionPreview]:
    preview = preview_selection(conn, group_id, candidate_limit=None)
    if preview.no_catalog_books or not preview.candidates:
        raise ValueError("Não encontramos livros disponíveis para este ciclo.")
    return secrets.choice(preview.candidates), preview

