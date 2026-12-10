import sqlite3
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from database.init_db import migrate
from tests.test_group_admin import admin_api
from tests.test_selection import ROOT, prepare_group


def test_polls_appear_in_chat_and_members_can_change_votes(admin_api):
    client, _, actor, group_id, host_id, member_id, other_id, _ = admin_api
    url = f"/api/groups/{group_id}/polls"
    response = client.post(url, json={"question": " Qual livro? ", "options": [" A ", "B"], "multiple": False})
    assert response.status_code == 201
    poll = response.json()
    options = [option["id"] for option in poll["options"]]
    assert client.get(f"/api/groups/{group_id}/messages").json()[-1]["poll_id"] == poll["id"]
    assert client.get(f"/api/groups/{group_id}/messages").json()[-1]["content"] == "Qual livro?"
    assert client.get(url, params={"message_ids": poll["message_id"]}).json() == [poll]
    assert client.get(url, params={"message_ids": -1}).status_code == 422
    vote_url = f"{url}/{poll['id']}/vote"
    actor["id"] = member_id
    assert client.post(url, json={"question": "Outro", "options": ["A", "B"]}).status_code == 403
    assert client.get(f"/api/groups/{other_id}/polls").status_code == 403
    assert client.put(vote_url, json={"option_ids": options}).status_code == 422
    assert client.put(vote_url, json={"option_ids": [99999]}).status_code == 422
    assert client.put(vote_url, json={"option_ids": [options[0]]}).json()["options"][0]["selected"] is True
    updated = client.put(vote_url, json={"option_ids": [options[1]]}).json()
    assert [len(option["voters"]) for option in updated["options"]] == [0, 1]
    assert updated["options"][1]["voters"][0]["id"] == member_id
    assert client.put(vote_url, json={"option_ids": []}).json()["options"][1]["voters"] == []
    actor["id"] = host_id
    assert client.put(f"/api/groups/{other_id}/polls/{poll['id']}/vote", json={"option_ids": []}).status_code == 404


def test_multiple_poll_votes_validation_moderation_and_member_removal(admin_api):
    client, conn, actor, group_id, host_id, member_id, _, _ = admin_api
    url = f"/api/groups/{group_id}/polls"
    for payload in [
        {"question": " ", "options": ["A", "B"]},
        {"question": "Pergunta", "options": ["A", " a "]},
        {"question": "Pergunta", "options": ["A", " "]},
        {"question": "Pergunta", "options": ["A"]},
    ]:
        assert client.post(url, json=payload).status_code == 422
    poll = client.post(url, json={"question": "Horários?", "options": ["A", "B"], "multiple": True}).json()
    options = [option["id"] for option in poll["options"]]
    client.put(f"/api/groups/{group_id}/members/{member_id}/chat-mute", json={"muted": True})
    client.put(f"/api/groups/{group_id}/chat", json={"enabled": False})
    assert client.post(url, json={"question": "Outra", "options": ["A", "B"]}).status_code == 201
    actor["id"] = member_id
    vote_url = f"{url}/{poll['id']}/vote"
    assert client.put(vote_url, json={"option_ids": [options[0], options[0]]}).status_code == 422
    assert all(option["selected"] for option in client.put(vote_url, json={"option_ids": options}).json()["options"])
    actor["id"] = host_id
    assert client.delete(f"/api/groups/{group_id}/members/{member_id}").status_code == 204
    assert conn.execute("SELECT COUNT(*) FROM group_poll_votes").fetchone()[0] == 0


def test_events_are_private_and_members_can_change_attendance(admin_api):
    client, conn, actor, group_id, host_id, member_id, other_id, _ = admin_api
    url = f"/api/groups/{group_id}/events"
    data = {"title": "Encontro", "description": "Conversa sobre o livro", "starts_at": "2027-02-14T19:30"}
    for invalid in ("2027-02-30T19:30", "2027-02-14", "2027-02-14T19:30Z", "2027-02-14T19:30:30"):
        assert client.post(url, json={**data, "starts_at": invalid}).status_code == 422
    assert client.post(url, json={**data, "description": " "}).status_code == 422
    response = client.post(url, json=data)
    assert response.status_code == 201
    created = response.json()
    assert created["starts_at"] == "2027-02-14T19:30"
    assert client.get(url).json()[0]["title"] == "Encontro"
    event_url = f"{url}/{created['id']}/response"
    actor["id"] = member_id
    assert client.post(url, json=data).status_code == 403
    assert client.get(f"/api/groups/{other_id}/events").status_code == 403
    assert client.put(event_url, json={"response": "wrong"}).status_code == 422
    assert client.put(event_url, json={"response": "going"}).json()["my_response"] == "going"
    changed = client.put(event_url, json={"response": "maybe"}).json()
    assert changed["responses"]["going"] == []
    assert changed["responses"]["maybe"][0]["id"] == member_id
    actor["id"] = host_id
    assert client.put(f"/api/groups/{other_id}/events/{created['id']}/response", json={"response": "going"}).status_code == 404
    assert client.delete(f"/api/groups/{group_id}/members/{member_id}").status_code == 204
    assert conn.execute("SELECT COUNT(*) FROM group_event_responses").fetchone()[0] == 0
    assert client.delete(f"/api/groups/{group_id}").status_code == 204
    assert conn.execute("SELECT COUNT(*) FROM group_events").fetchone()[0] == 0


def test_migration_adds_activities_to_existing_database():
    conn = sqlite3.connect(":memory:")
    conn.executescript((ROOT / "database" / "schema.sql").read_text(encoding="utf-8"))
    for table in ("group_poll_votes", "group_poll_options", "group_polls", "group_event_responses", "group_events"):
        conn.execute(f"DROP TABLE {table}")
    migrate(conn)
    migrate(conn)
    tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"group_polls", "group_poll_options", "group_poll_votes", "group_events", "group_event_responses"} <= tables
    conn.close()


def test_updating_calendar_preserves_responses_and_canceling_hides_upcoming(admin_api):
    client, _, actor, group_id, host_id, member_id, other_id, cycle_id = admin_api
    base = f"/api/groups/{group_id}/events"
    future = (datetime.now(UTC) + timedelta(days=2)).replace(hour=19, minute=30, second=0, microsecond=0)
    payload = {
        "title": "Conversa", "description": "Traga suas perguntas.", "location": "Biblioteca",
        "cycle_id": cycle_id, "starts_at": future.strftime("%Y-%m-%dT%H:%M"),
        "time_zone": "America/New_York", "duration_minutes": 90,
    }
    assert client.post(f"/api/groups/{other_id}/events", json=payload).status_code == 422
    created = client.post(base, json=payload)
    assert created.status_code == 201, created.text
    event = created.json()
    expected = future.replace(tzinfo=ZoneInfo("America/New_York")).astimezone(UTC)
    assert datetime.fromisoformat(event["starts_at_utc"]) == expected
    assert event["book_title"] == "Leitura atual"
    assert event["duration_minutes"] == 90
    path = f"{base}/{event['id']}"

    actor["id"] = member_id
    assert client.put(f"{path}/response", json={"response": "going"}).status_code == 200
    assert client.put(path, json=payload).status_code == 403
    assert client.post(f"{path}/cancel").status_code == 403
    assert [item["id"] for item in client.get("/api/groups/events/upcoming").json()] == [event["id"]]

    actor["id"] = host_id
    updated = client.put(path, json={**payload, "location": "Sala 2"}).json()
    assert updated["location"] == "Sala 2"
    assert updated["responses"]["going"][0]["id"] == member_id
    canceled = client.post(f"{path}/cancel").json()
    assert canceled["canceled_at"]
    assert client.post(f"{path}/cancel").json() == canceled
    assert client.get("/api/groups/events/upcoming").json() == []
    assert client.put(path, json=payload).status_code == 409
    assert client.put(f"{path}/response", json={"response": "going"}).status_code == 409


def test_migration_keeps_legacy_events_responses_and_theme_preferences():
    with sqlite3.connect(":memory:") as conn:
        conn.executescript((ROOT / "database" / "schema.sql").read_text(encoding="utf-8"))
        group_id, host_id, _ = prepare_group(conn)
        theme_id = conn.execute("SELECT id FROM themes WHERE name='Fantasia'").fetchone()[0]
        conn.execute("INSERT INTO user_theme_preferences VALUES (?, ?)", (host_id, theme_id))
        event_id = conn.execute(
            "INSERT INTO group_events(group_id, title, description, starts_at) VALUES (?, 'Encontro', 'Leitura', '2027-02-14T19:30')",
            (group_id,),
        ).lastrowid
        conn.execute("INSERT INTO group_event_responses VALUES (?, ?, ?, 'going')", (event_id, group_id, host_id))
        for column in ("time_zone", "cycle_id", "location", "duration_minutes", "canceled_at"):
            conn.execute(f"ALTER TABLE group_events DROP COLUMN {column}")
        migrate(conn)
        migrate(conn)
        assert conn.execute("SELECT starts_at, duration_minutes FROM group_events").fetchone() == ("2027-02-14T19:30", 60)
        assert conn.execute("SELECT response FROM group_event_responses").fetchone() == ("going",)
        assert conn.execute("SELECT theme_id FROM user_theme_preferences WHERE user_id=?", (host_id,)).fetchone() == (theme_id,)
        assert conn.execute("SELECT COUNT(*) FROM themes").fetchone() == (30,)
        assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
