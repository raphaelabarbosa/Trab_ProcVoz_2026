from pathlib import Path
import sqlite3

import pytest
import httpx
from fastapi import HTTPException

from backend.app.routers.groups import select_cycle
from backend.app.schemas import CycleSelectInput
from backend.app.services.selection import preview_selection


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def no_remote_catalog(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr("backend.app.services.selection.search_open_library", lambda *_args, **_kwargs: [])


def db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript((ROOT / "database" / "schema.sql").read_text(encoding="utf-8"))
    return conn


def prepare_group(conn: sqlite3.Connection) -> tuple[int, int, int]:
    conn.execute("INSERT INTO themes(name) VALUES ('Fantasia')")
    theme_id = conn.execute("SELECT id FROM themes").fetchone()[0]
    conn.execute("INSERT INTO users(name,email,password_hash,password_salt) VALUES ('Host','h@x.com','x','x')")
    conn.execute("INSERT INTO users(name,email,password_hash,password_salt) VALUES ('Membro','m@x.com','x','x')")
    host_id, member_id = [row[0] for row in conn.execute("SELECT id FROM users ORDER BY id").fetchall()]
    conn.execute(
        "INSERT INTO reading_groups(name,host_user_id,visibility,theme_mode,fixed_theme_id,invite_code) VALUES ('Clube',?,'public','fixed',?,'TESTE')",
        (host_id, theme_id),
    )
    group_id = conn.execute("SELECT id FROM reading_groups").fetchone()[0]
    conn.execute("INSERT INTO group_members(group_id,user_id,role) VALUES (?,?,'host')", (group_id, host_id))
    conn.execute("INSERT INTO group_members(group_id,user_id,role) VALUES (?,?,'member')", (group_id, member_id))
    return group_id, host_id, member_id


def add_book(conn: sqlite3.Connection, theme_id: int, title: str) -> int:
    cur = conn.execute("INSERT INTO books(title,author,page_count) VALUES (?, 'Autor', 100)", (title,))
    book_id = cur.lastrowid
    conn.execute("INSERT INTO book_themes(book_id,theme_id) VALUES (?,?)", (book_id, theme_id))
    return book_id


def test_removes_book_read_by_any_member():
    conn = db()
    group_id, _, member_id = prepare_group(conn)
    theme_id = conn.execute("SELECT id FROM themes").fetchone()[0]
    read_book = add_book(conn, theme_id, "Já lido")
    new_book = add_book(conn, theme_id, "Novo")
    conn.execute("INSERT INTO user_read_books(user_id,book_id) VALUES (?,?)", (member_id, read_book))

    preview = preview_selection(conn, group_id)

    assert preview.reread_required is False
    assert preview.unread_total == 1
    assert [book["id"] for book in preview.candidates] == [new_book]


def test_requires_reread_only_when_every_eligible_book_was_read():
    conn = db()
    group_id, host_id, member_id = prepare_group(conn)
    theme_id = conn.execute("SELECT id FROM themes").fetchone()[0]
    first = add_book(conn, theme_id, "Primeiro")
    second = add_book(conn, theme_id, "Segundo")
    conn.execute("INSERT INTO user_read_books(user_id,book_id) VALUES (?,?)", (host_id, first))
    conn.execute("INSERT INTO user_read_books(user_id,book_id) VALUES (?,?)", (member_id, second))

    preview = preview_selection(conn, group_id)

    assert preview.reread_required is True
    assert preview.unread_total == 0
    assert {book["id"] for book in preview.candidates} == {first, second}


def test_host_can_define_eligible_book_manually():
    conn = db()
    group_id, host_id, member_id = prepare_group(conn)
    theme_id = conn.execute("SELECT id FROM themes").fetchone()[0]
    read_book = add_book(conn, theme_id, "Já lido")
    selected_book = add_book(conn, theme_id, "Escolhido pelo host")
    conn.execute("INSERT INTO user_read_books(user_id,book_id) VALUES (?,?)", (member_id, read_book))
    host = conn.execute("SELECT * FROM users WHERE id=?", (host_id,)).fetchone()

    cycle = select_cycle(
        group_id,
        CycleSelectInput(cycle_key="2099-01", book_id=selected_book),
        user=host,
        conn=conn,
    )

    assert cycle["book"]["id"] == selected_book
    assert "manualmente pelo host" in cycle["selection_reason"]
    assert len(cycle["progress"]) == 2


def test_host_cannot_manually_select_book_removed_by_history():
    conn = db()
    group_id, host_id, member_id = prepare_group(conn)
    theme_id = conn.execute("SELECT id FROM themes").fetchone()[0]
    read_book = add_book(conn, theme_id, "Já lido")
    add_book(conn, theme_id, "Ainda não lido")
    conn.execute("INSERT INTO user_read_books(user_id,book_id) VALUES (?,?)", (member_id, read_book))
    host = conn.execute("SELECT * FROM users WHERE id=?", (host_id,)).fetchone()

    with pytest.raises(HTTPException) as exc:
        select_cycle(
            group_id,
            CycleSelectInput(cycle_key="2099-02", book_id=read_book),
            user=host,
            conn=conn,
        )

    assert exc.value.status_code == 422
    assert "não está entre as opções elegíveis" in exc.value.detail


def test_discovers_and_persists_open_library_books_for_the_active_theme(monkeypatch: pytest.MonkeyPatch):
    conn = db()
    group_id, _, _ = prepare_group(conn)
    discovered = {
        "external_id": "OL123W",
        "title": "Fantasia descoberta",
        "author": "Autora",
        "page_count": 321,
        "isbn": "9780000000001",
        "cover_url": None,
        "theme_names": [],
    }
    monkeypatch.setattr(
        "backend.app.services.selection.search_open_library",
        lambda *_args, **_kwargs: [discovered],
    )

    preview = preview_selection(conn, group_id)

    persisted = conn.execute("SELECT * FROM books WHERE external_id='OL123W'").fetchone()
    assert persisted["external_source"] == "openlibrary"
    assert preview.eligible_total == 1
    assert preview.candidates[0]["title"] == "Fantasia descoberta"
    assert conn.execute(
        """
        SELECT 1 FROM book_themes bt JOIN themes t ON t.id=bt.theme_id
        WHERE bt.book_id=? AND t.name='Fantasia'
        """,
        (persisted["id"],),
    ).fetchone()


def test_uses_local_books_when_open_library_is_unavailable(monkeypatch: pytest.MonkeyPatch):
    conn = db()
    group_id, _, _ = prepare_group(conn)
    theme_id = conn.execute("SELECT id FROM themes").fetchone()[0]
    local_book = add_book(conn, theme_id, "Livro local")
    monkeypatch.setattr(
        "backend.app.services.selection.search_open_library",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(httpx.ConnectError("offline")),
    )

    preview = preview_selection(conn, group_id)

    assert [book["id"] for book in preview.candidates] == [local_book]

