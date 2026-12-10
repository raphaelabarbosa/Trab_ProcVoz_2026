import sqlite3

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.app.db import get_db
from backend.app.deps import current_user
from backend.app.routers.groups import create_group, router, select_cycle, update_progress
from backend.app.schemas import CycleSelectInput, GroupCreateInput, ProgressInput
from tests.test_selection import ROOT, add_book, prepare_group


@pytest.fixture
def admin_api():
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript((ROOT / "database" / "schema.sql").read_text(encoding="utf-8"))
    group_id, host_id, member_id = prepare_group(conn)
    theme_id = conn.execute("SELECT id FROM themes").fetchone()[0]
    book_id = add_book(conn, theme_id, "Leitura atual")
    add_book(conn, theme_id, "Próxima leitura")
    host = conn.execute("SELECT * FROM users WHERE id=?", (host_id,)).fetchone()
    cycle = select_cycle(group_id, CycleSelectInput(book_id=book_id), user=host, conn=conn)
    update_progress(group_id, ProgressInput(current_page=100), user=host, conn=conn)
    other_group = create_group(GroupCreateInput(name="Outro clube"), user=host, conn=conn)
    actor = {"id": host_id}
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_db] = lambda: conn
    app.dependency_overrides[current_user] = lambda: conn.execute("SELECT * FROM users WHERE id=?", (actor["id"],)).fetchone()
    with TestClient(app) as client:
        yield client, conn, actor, group_id, host_id, member_id, other_group["id"], cycle["id"]
    conn.close()


def test_delete_club_cascades_only_its_data_and_preserves_accounts_history_catalog(admin_api):
    client, conn, _, group_id, _, _, other_id, _ = admin_api
    response = client.delete(f"/api/groups/{group_id}")
    assert response.status_code == 204
    assert response.content == b""
    assert conn.execute("SELECT id FROM reading_groups WHERE id=?", (group_id,)).fetchone() is None
    for table in ("group_members", "reading_cycles"):
        assert conn.execute(f"SELECT COUNT(*) FROM {table} WHERE group_id=?", (group_id,)).fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM reading_progress").fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 2
    assert conn.execute("SELECT COUNT(*) FROM user_read_books").fetchone()[0] == 1
    assert conn.execute("SELECT COUNT(*) FROM books").fetchone()[0] == 2
    assert client.get(f"/api/groups/{other_id}").status_code == 200
    assert client.delete(f"/api/groups/{group_id}").status_code == 404


def test_removing_inactive_member_revokes_access_and_unlocks_next_reading(admin_api):
    client, conn, actor, group_id, host_id, member_id, _, cycle_id = admin_api
    assert client.get(f"/api/groups/{group_id}").json()["current_cycle"]["all_finished"] is False
    assert client.delete(f"/api/groups/{group_id}/members/{member_id}").status_code == 204
    detail = client.get(f"/api/groups/{group_id}").json()
    assert [member["id"] for member in detail["members"]] == [host_id]
    assert detail["current_cycle"]["all_finished"] is True
    assert conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 2
    actor["id"] = member_id
    assert client.get(f"/api/groups/{group_id}").status_code == 403
    assert client.put(f"/api/groups/{group_id}/progress", json={"current_page": 100, "cycle_id": cycle_id}).status_code == 403
    actor["id"] = host_id
    assert client.post(f"/api/groups/{group_id}/cycles", json={"expected_cycle_id": cycle_id}).status_code == 201


def test_member_cannot_delete_club_or_remove_people(admin_api):
    client, conn, actor, group_id, host_id, member_id, _, _ = admin_api
    actor["id"] = member_id
    assert client.delete(f"/api/groups/{group_id}").status_code == 403
    assert client.delete(f"/api/groups/{group_id}/members/{host_id}").status_code == 403
    assert client.delete(f"/api/groups/{group_id}/members/{member_id}").status_code == 403
    assert conn.execute("SELECT COUNT(*) FROM group_members WHERE group_id=?", (group_id,)).fetchone()[0] == 2


def test_host_cannot_be_removed_and_target_must_belong_to_club(admin_api):
    client, conn, _, group_id, host_id, member_id, other_id, _ = admin_api
    assert client.delete(f"/api/groups/{group_id}/members/{host_id}").status_code == 409
    assert client.delete(f"/api/groups/{other_id}/members/{member_id}").status_code == 404
    assert client.delete(f"/api/groups/{group_id}/members/99999").status_code == 404
    assert conn.execute("SELECT COUNT(*) FROM group_members WHERE group_id=?", (group_id,)).fetchone()[0] == 2


def test_administration_requires_authentication(admin_api):
    client, _, _, group_id, _, member_id, _, _ = admin_api
    del client.app.dependency_overrides[current_user]
    assert client.delete(f"/api/groups/{group_id}").status_code == 401
    assert client.delete(f"/api/groups/{group_id}/members/{member_id}").status_code == 401


def test_member_profile_is_limited_to_people_in_shared_club_and_excludes_private_data(admin_api):
    client, conn, actor, group_id, host_id, member_id, other_id, _ = admin_api
    theme_id = conn.execute("SELECT id FROM themes LIMIT 1").fetchone()[0]
    conn.execute(
        "INSERT INTO user_theme_preferences(user_id, theme_id) VALUES (?, ?)",
        (member_id, theme_id),
    )
    conn.commit()

    profile = client.get(f"/api/groups/{group_id}/members/{member_id}/profile")
    assert profile.status_code == 200
    assert profile.json()["id"] == member_id
    assert profile.json()["role"] == "member"
    assert profile.json()["themes"] == [{"id": theme_id, "name": conn.execute(
        "SELECT name FROM themes WHERE id=?", (theme_id,)
    ).fetchone()[0]}]
    assert "email" not in profile.json()
    assert profile.json()["read_books"] == []
    conn.execute("INSERT INTO user_read_books(user_id, book_id, finished_at) VALUES (?, 1, '2026-01-02')", (member_id,))
    conn.commit()
    history = client.get(f"/api/groups/{group_id}/members/{member_id}/profile").json()["read_books"]
    assert [(book["id"], book["finished_at"]) for book in history] == [(1, "2026-01-02")]
    assert client.get(f"/api/groups/{other_id}/members/{member_id}/profile").status_code == 404

    actor["id"] = member_id
    assert client.get(f"/api/groups/{group_id}/members/{host_id}/profile").status_code == 200
    del client.app.dependency_overrides[current_user]
    assert client.get(f"/api/groups/{group_id}/members/{host_id}/profile").status_code == 401


def test_fixed_themes_create_edit_validate_and_preserve_current_cycle(admin_api):
    client, conn, actor, group_id, host_id, member_id, other_id, cycle_id = admin_api
    first = conn.execute("SELECT id FROM themes").fetchone()[0]
    second = conn.execute("INSERT INTO themes(name) VALUES ('Mistério')").lastrowid
    conn.commit()
    payload = {"name": "Clube temático", "theme_mode": "fixed", "fixed_theme_ids": [first, second]}
    response = client.post("/api/groups", json=payload)
    assert response.status_code == 201
    new_group = response.json()
    assert {t["id"] for t in new_group["fixed_themes"]} == {first, second}
    assert {t["id"] for t in next(g for g in client.get("/api/groups").json() if g["id"] == new_group["id"])["fixed_themes"]} == {first, second}
    assert client.post("/api/groups", json={**payload, "fixed_theme_ids": []}).status_code == 422
    assert client.post("/api/groups", json={**payload, "fixed_theme_ids": [first, first]}).status_code == 422
    assert client.post("/api/groups", json={**payload, "fixed_theme_ids": [first, 99999]}).status_code == 422
    assert client.post("/api/groups", json={"name": "Legado", "theme_mode": "fixed", "fixed_theme_id": first}).status_code == 201
    url = f"/api/groups/{group_id}/fixed-themes"
    actor["id"] = member_id
    assert client.put(url, json={"fixed_theme_ids": [second]}).status_code == 403
    actor["id"] = host_id
    assert client.put(f"/api/groups/{other_id}/fixed-themes", json={"fixed_theme_ids": [second]}).status_code == 409
    assert client.put(url, json={"fixed_theme_ids": [99999]}).status_code == 422
    assert client.get(f"/api/groups/{group_id}").json()["fixed_themes"][0]["id"] == first
    updated = client.put(url, json={"fixed_theme_ids": [first, second]}).json()
    assert {t["id"] for t in updated["fixed_themes"]} == {first, second}
    assert updated["current_cycle"]["id"] == cycle_id
    updated = client.put(url, json={"fixed_theme_ids": [second]}).json()
    assert [t["id"] for t in updated["fixed_themes"]] == [second]
