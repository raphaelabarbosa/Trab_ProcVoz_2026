import sqlite3

from backend.app.routers.groups import post_group_message
from backend.app.schemas import GroupMessageInput
from database.init_db import migrate
from tests.test_group_admin import admin_api
from tests.test_selection import ROOT, prepare_group


def test_chat_is_private_to_group_members(admin_api):
    client, conn, actor, group_id, host_id, member_id, other_id, _ = admin_api

    response = client.post(f"/api/groups/{group_id}/messages", json={"content": "Olá, clube!"})
    assert response.status_code == 201
    assert response.json()["author"] == "Host"

    actor["id"] = member_id
    response = client.get(f"/api/groups/{group_id}/messages")
    assert response.status_code == 200
    assert [item["content"] for item in response.json()] == ["Olá, clube!"]
    assert client.get(f"/api/groups/{other_id}/messages").status_code == 403
    assert client.post(f"/api/groups/{other_id}/messages", json={"content": "Intruso"}).status_code == 403

    actor["id"] = host_id
    assert client.delete(f"/api/groups/{group_id}/members/{member_id}").status_code == 204
    actor["id"] = member_id
    assert client.get(f"/api/groups/{group_id}/messages").status_code == 403
    assert client.post(f"/api/groups/{group_id}/messages", json={"content": "Intruso"}).status_code == 403
    assert conn.execute("SELECT COUNT(*) FROM group_messages WHERE group_id=?", (group_id,)).fetchone()[0] == 1


def test_chat_validates_content_and_requires_authentication(admin_api):
    client, conn, _, group_id, _, _, _, _ = admin_api
    for content in ("", "   ", "x" * 1001):
        assert client.post(f"/api/groups/{group_id}/messages", json={"content": content}).status_code == 422

    assert client.post(f"/api/groups/{group_id}/messages", json={"content": " x "}).json()["content"] == "x"
    assert conn.execute("SELECT COUNT(*) FROM group_messages").fetchone()[0] == 1

    from backend.app.deps import current_user
    del client.app.dependency_overrides[current_user]
    assert client.get(f"/api/groups/{group_id}/messages").status_code == 401
    assert client.post(f"/api/groups/{group_id}/messages", json={"content": "x"}).status_code == 401


def test_chat_incremental_pages_are_ordered_without_duplicates(admin_api):
    client, conn, _, group_id, host_id, _, _, _ = admin_api
    conn.executemany(
        "INSERT INTO group_messages(group_id, user_id, content) VALUES (?, ?, ?)",
        ((group_id, host_id, str(index)) for index in range(205)),
    )
    conn.commit()

    latest = client.get(f"/api/groups/{group_id}/messages").json()
    assert len(latest) == 100
    assert [item["content"] for item in latest] == [str(index) for index in range(105, 205)]

    first = client.get(f"/api/groups/{group_id}/messages?after_id=1").json()
    second = client.get(f"/api/groups/{group_id}/messages?after_id={first[-1]['id']}").json()
    third = client.get(f"/api/groups/{group_id}/messages?after_id={second[-1]['id']}").json()
    all_messages = first + second + third
    assert [item["content"] for item in all_messages] == [str(index) for index in range(1, 205)]
    assert len({item["id"] for item in all_messages}) == len(all_messages)
    earlier = client.get(f"/api/groups/{group_id}/messages?before_id={latest[0]['id']}").json()
    assert [item["content"] for item in earlier] == [str(index) for index in range(5, 105)]
    assert client.get(f"/api/groups/{group_id}/messages?after_id=1&before_id=5").status_code == 422


def test_deleting_club_cascades_chat_messages_only_for_that_club(admin_api):
    client, conn, _, group_id, _, _, other_id, _ = admin_api
    client.post(f"/api/groups/{group_id}/messages", json={"content": "Apagar"})
    client.post(f"/api/groups/{other_id}/messages", json={"content": "Preservar"})

    assert client.delete(f"/api/groups/{group_id}").status_code == 204
    assert conn.execute("SELECT COUNT(*) FROM group_messages WHERE group_id=?", (group_id,)).fetchone()[0] == 0
    assert [item["content"] for item in client.get(f"/api/groups/{other_id}/messages").json()] == ["Preservar"]


def test_chat_messages_survive_sqlite_reconnection(tmp_path):
    db_path = tmp_path / "messages.db"
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript((ROOT / "database" / "schema.sql").read_text(encoding="utf-8"))
    group_id, host_id, _ = prepare_group(conn)
    host = conn.execute("SELECT * FROM users WHERE id=?", (host_id,)).fetchone()
    message = post_group_message(group_id, GroupMessageInput(content="Persistente"), user=host, conn=conn)
    conn.close()

    with sqlite3.connect(db_path) as reopened:
        assert reopened.execute("SELECT content FROM group_messages WHERE id=?", (message["id"],)).fetchone()[0] == "Persistente"


def test_host_can_disable_and_enable_chat_without_losing_history(admin_api):
    client, _, actor, group_id, host_id, member_id, other_id, _ = admin_api
    assert client.post(f"/api/groups/{group_id}/messages", json={"content": "Antes"}).status_code == 201
    response = client.put(f"/api/groups/{group_id}/chat", json={"enabled": False})
    assert response.status_code == 200
    assert response.json()["chat_enabled"] is False
    assert client.post(f"/api/groups/{group_id}/messages", json={"content": "Host"}).status_code == 201
    assert client.post(f"/api/groups/{other_id}/messages", json={"content": "Outro clube"}).status_code == 201
    actor["id"] = member_id
    assert client.post(f"/api/groups/{group_id}/messages", json={"content": "Membro"}).status_code == 403
    assert [m["content"] for m in client.get(f"/api/groups/{group_id}/messages").json()] == ["Antes", "Host"]
    assert client.put(f"/api/groups/{group_id}/chat", json={"enabled": True}).status_code == 403
    actor["id"] = host_id
    assert client.put(f"/api/groups/{group_id}/chat", json={"enabled": True}).json()["chat_enabled"] is True
    actor["id"] = member_id
    assert client.post(f"/api/groups/{group_id}/messages", json={"content": "Depois"}).status_code == 201


def test_host_can_mute_and_unmute_only_members_of_the_club(admin_api):
    client, _, actor, group_id, host_id, member_id, other_id, _ = admin_api
    url = f"/api/groups/{group_id}/members/{member_id}/chat-mute"
    response = client.put(url, json={"muted": True})
    assert response.status_code == 200
    assert next(m for m in response.json()["members"] if m["id"] == member_id)["chat_muted"] is True
    assert client.put(f"/api/groups/{group_id}/members/{host_id}/chat-mute", json={"muted": True}).status_code == 409
    assert client.put(f"/api/groups/{other_id}/members/{member_id}/chat-mute", json={"muted": True}).status_code == 404
    actor["id"] = member_id
    assert client.get(f"/api/groups/{group_id}").json()["my_chat_muted"] is True
    assert client.get(f"/api/groups/{group_id}/messages").status_code == 200
    assert client.post(f"/api/groups/{group_id}/messages", json={"content": "Bloqueada"}).status_code == 403
    assert client.put(url, json={"muted": False}).status_code == 403
    actor["id"] = host_id
    assert client.put(url, json={"muted": False}).status_code == 200
    actor["id"] = member_id
    assert client.post(f"/api/groups/{group_id}/messages", json={"content": "Permitida"}).status_code == 201


def test_chat_moderation_migration_preserves_existing_rows_and_is_idempotent():
    conn = sqlite3.connect(":memory:")
    conn.executescript("""
        CREATE TABLE reading_groups (id INTEGER PRIMARY KEY);
        CREATE TABLE group_members (group_id INTEGER, user_id INTEGER);
        CREATE TABLE reading_cycles (id INTEGER PRIMARY KEY, closed_at TEXT);
        INSERT INTO reading_groups VALUES (1);
        INSERT INTO group_members VALUES (1, 2);
    """)
    migrate(conn)
    migrate(conn)
    assert conn.execute("SELECT chat_enabled FROM reading_groups").fetchone()[0] == 1
    assert conn.execute("SELECT chat_muted FROM group_members").fetchone()[0] == 0
    conn.close()


def test_fixed_theme_migration_keeps_legacy_theme():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript((ROOT / "database" / "schema.sql").read_text(encoding="utf-8"))
    group_id, _, _ = prepare_group(conn)
    theme_id = conn.execute("SELECT fixed_theme_id FROM reading_groups WHERE id=?", (group_id,)).fetchone()[0]
    conn.execute("DROP TABLE group_fixed_themes")
    migrate(conn)
    migrate(conn)
    assert [row["theme_id"] for row in conn.execute("SELECT theme_id FROM group_fixed_themes WHERE group_id=?", (group_id,))] == [theme_id]
    conn.close()
