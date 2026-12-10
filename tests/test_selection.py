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


def test_fixed_themes_include_any_selected_theme_without_duplicate_books():
    conn = db()
    group_id, _, member_id = prepare_group(conn)
    first_theme = conn.execute("SELECT id FROM themes").fetchone()[0]
    second_theme = conn.execute("INSERT INTO themes(name) VALUES ('Mistério')").lastrowid
    other_theme = conn.execute("INSERT INTO themes(name) VALUES ('Poesia')").lastrowid
    conn.executemany("INSERT INTO group_fixed_themes(group_id,theme_id) VALUES (?,?)", [(group_id, first_theme), (group_id, second_theme)])
    shared = add_book(conn, first_theme, "Ambos")
    conn.execute("INSERT INTO book_themes(book_id,theme_id) VALUES (?,?)", (shared, second_theme))
    read = add_book(conn, second_theme, "Já lido")
    other = add_book(conn, other_theme, "Outro")
    conn.execute("INSERT INTO user_read_books(user_id,book_id) VALUES (?,?)", (member_id, read))

    preview = preview_selection(conn, group_id)

    assert {theme["id"] for theme in preview.themes} == {first_theme, second_theme}
    assert preview.theme is None
    assert preview.eligible_total == 2
    assert [book["id"] for book in preview.candidates] == [shared]
    assert other not in {book["id"] for book in preview.candidates}
    conn.execute("INSERT INTO user_read_books(user_id,book_id) VALUES (?,?)", (member_id, shared))
    reread = preview_selection(conn, group_id)
    assert reread.reread_required is True
    assert {book["id"] for book in reread.candidates} == {shared, read}


def test_fixed_themes_search_each_catalog_and_continue_after_failure(monkeypatch: pytest.MonkeyPatch):
    conn = db()
    group_id, _, _ = prepare_group(conn)
    second_theme = conn.execute("INSERT INTO themes(name) VALUES ('Mistério')").lastrowid
    conn.execute("INSERT INTO group_fixed_themes(group_id,theme_id) VALUES (?,?)", (group_id, second_theme))
    queries = []

    def search(query, limit):
        queries.append(query)
        if query == "Fantasia":
            raise httpx.ConnectError("offline")
        return [{"external_id": "OL9W", "title": "Mistério novo", "author": "Autor", "page_count": 123, "isbn": None, "cover_url": None, "theme_names": []}]

    monkeypatch.setattr("backend.app.services.selection.search_open_library", search)
    preview = preview_selection(conn, group_id)
    assert sorted(queries) == ["Fantasia", "Mistério"]
    assert [book["title"] for book in preview.candidates] == ["Mistério novo"]
    assert conn.execute("SELECT 1 FROM book_themes WHERE theme_id=?", (second_theme,)).fetchone()


def test_confirmation_revalidates_eligibility_after_fixed_theme_change():
    conn = db()
    group_id, host_id, _ = prepare_group(conn)
    first_theme = conn.execute("SELECT id FROM themes").fetchone()[0]
    second_theme = conn.execute("INSERT INTO themes(name) VALUES ('Mistério')").lastrowid
    old_book = add_book(conn, first_theme, "Fantasia")
    new_book = add_book(conn, second_theme, "Mistério")
    host = conn.execute("SELECT * FROM users WHERE id=?", (host_id,)).fetchone()
    conn.execute("UPDATE reading_groups SET fixed_theme_id=? WHERE id=?", (second_theme, group_id))
    conn.commit()
    with pytest.raises(HTTPException) as exc:
        select_cycle(group_id, CycleSelectInput(cycle_key="2099-01", book_id=old_book), user=host, conn=conn)
    assert exc.value.status_code == 422
    cycle = select_cycle(group_id, CycleSelectInput(cycle_key="2099-01", book_id=new_book), user=host, conn=conn)
    assert cycle["book"]["id"] == new_book


def test_multiple_fixed_themes_are_preserved_in_cycle_reason():
    conn = db()
    group_id, host_id, _ = prepare_group(conn)
    second_theme = conn.execute("INSERT INTO themes(name) VALUES ('Mistério')").lastrowid
    conn.execute("INSERT INTO group_fixed_themes(group_id,theme_id) VALUES (?,?)", (group_id, second_theme))
    book_id = add_book(conn, second_theme, "Mistério")
    host = conn.execute("SELECT * FROM users WHERE id=?", (host_id,)).fetchone()
    cycle = select_cycle(group_id, CycleSelectInput(cycle_key="2099-01", book_id=book_id), user=host, conn=conn)
    assert cycle["book"]["id"] == book_id
    assert cycle["theme"] is None
    assert "Fantasia, Mistério" in cycle["selection_reason"]

