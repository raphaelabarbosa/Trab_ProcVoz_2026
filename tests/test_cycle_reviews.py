import sqlite3

from database.init_db import migrate
from backend.app.routers.users import router as users_router
from tests.test_group_admin import admin_api
from tests.test_selection import ROOT


def test_reviews_enforce_completion_validate_and_appear_in_both_histories(admin_api):
    client, conn, actor, group_id, host_id, member_id, other_id, cycle_id = admin_api
    client.app.include_router(users_router)
    url = f"/api/groups/{group_id}/cycles/{cycle_id}/review"
    actor["id"] = member_id
    assert client.put(url, json={"rating": 4}).status_code == 409
    assert client.put(f"/api/groups/{other_id}/cycles/{cycle_id}/review", json={"rating": 4}).status_code == 403
    actor["id"] = host_id
    assert client.put(f"/api/groups/{other_id}/cycles/{cycle_id}/review", json={"rating": 4}).status_code == 404
    for rating in (0, 6, 2.5, True):
        assert client.put(url, json={"rating": rating}).status_code == 422
    assert client.put(url, json={"rating": 3, "review_text": "x" * 2001}).status_code == 422
    assert client.put(url, json={"rating": 4, "review_text": "  Muito bom!  "}).status_code == 200
    assert client.put(url, json={"rating": 5, "review_text": "Novo texto"}).status_code == 200
    reviews = client.get(f"/api/groups/{group_id}").json()["history"][0]["reviews"]
    assert [(r["user_id"], r["rating"], r["review_text"]) for r in reviews] == [(host_id, 5, "Novo texto")]
    profile = client.get("/api/users/me/cycle-reviews").json()
    assert [(r["cycle_id"], r["title"], r["rating"]) for r in profile] == [(cycle_id, "Leitura atual", 5)]
    actor["id"] = member_id
    assert client.get("/api/users/me/cycle-reviews").json() == []
    assert client.get(f"/api/groups/{group_id}").json()["history"][0]["reviews"][0]["review_text"] == "Novo texto"
    actor["id"] = host_id
    assert client.delete(f"/api/groups/{group_id}/members/{member_id}").status_code == 204
    actor["id"] = member_id
    assert client.put(url, json={"rating": 3}).status_code == 403
    assert conn.execute("SELECT COUNT(*) FROM cycle_reviews").fetchone()[0] == 1


def test_review_after_early_close_does_not_mark_book_as_read(admin_api):
    client, conn, actor, group_id, host_id, member_id, _, cycle_id = admin_api
    client.app.include_router(users_router)
    assert client.post(f"/api/groups/{group_id}/cycles/{cycle_id}/close").status_code == 200
    actor["id"] = member_id
    url = f"/api/groups/{group_id}/cycles/{cycle_id}/review"
    assert client.put(url, json={"rating": 3}).status_code == 200
    assert conn.execute("SELECT COUNT(*) FROM user_read_books WHERE user_id=?", (member_id,)).fetchone()[0] == 0
    assert client.get("/api/users/me/cycle-reviews").json()[0]["review_text"] == ""
    actor["id"] = host_id
    assert client.post(f"/api/groups/{group_id}/cycles", json={"expected_cycle_id": cycle_id}).status_code == 201
    actor["id"] = member_id
    assert client.put(url, json={"rating": 4}).status_code == 200
    actor["id"] = host_id
    assert client.delete(f"/api/groups/{group_id}/members/{member_id}").status_code == 204
    actor["id"] = member_id
    assert client.get("/api/users/me/cycle-reviews").json()[0]["rating"] == 4
    assert client.get(f"/api/groups/{group_id}").status_code == 403
    actor["id"] = host_id
    assert client.delete(f"/api/groups/{group_id}").status_code == 204
    actor["id"] = member_id
    assert client.get("/api/users/me/cycle-reviews").json() == []


def test_completion_is_remembered_after_progress_is_lowered(admin_api):
    client, _, _, group_id, _, _, _, cycle_id = admin_api
    assert client.put(f"/api/groups/{group_id}/progress", json={"current_page": 50}).status_code == 200
    result = client.put(f"/api/groups/{group_id}/cycles/{cycle_id}/review", json={"rating": 5})
    assert result.status_code == 200
    assert result.json()["progress"][0]["completed_at"]


def test_current_member_can_review_a_superseded_cycle(admin_api):
    client, conn, actor, group_id, host_id, member_id, _, cycle_id = admin_api
    actor["id"] = member_id
    assert client.put(f"/api/groups/{group_id}/progress", json={"current_page": 100}).status_code == 200
    actor["id"] = host_id
    assert client.post(f"/api/groups/{group_id}/cycles", json={"expected_cycle_id": cycle_id}).status_code == 201
    new_user = conn.execute(
        "INSERT INTO users(name,email,password_hash,password_salt) VALUES ('Novo','novo@x.com','x','x')"
    ).lastrowid
    conn.execute("INSERT INTO group_members(group_id,user_id,role) VALUES (?,?,'member')", (group_id, new_user))
    conn.commit()
    actor["id"] = new_user
    assert client.put(f"/api/groups/{group_id}/cycles/{cycle_id}/review", json={"rating": 2}).status_code == 200


def test_previous_month_cycle_is_eligible_even_without_a_new_cycle(admin_api):
    client, conn, actor, group_id, _, member_id, _, cycle_id = admin_api
    conn.execute("UPDATE reading_cycles SET cycle_key='2000-01' WHERE id=?", (cycle_id,))
    conn.commit()
    actor["id"] = member_id
    assert client.get(f"/api/groups/{group_id}").json()["history"][0]["has_ended"] is True
    assert client.put(f"/api/groups/{group_id}/cycles/{cycle_id}/review", json={"rating": 2}).status_code == 200


def test_migration_preserves_progress_and_backfills_completion():
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript((ROOT / "database" / "schema.sql").read_text(encoding="utf-8"))
    conn.executescript("""
        INSERT INTO users(name,email,password_hash,password_salt) VALUES ('A','a@b.c','x','x');
        INSERT INTO books(title,author,page_count) VALUES ('Livro','Autor',100);
        INSERT INTO reading_groups(name,host_user_id,visibility,theme_mode) VALUES ('Clube',1,'public','free');
        INSERT INTO reading_cycles(group_id,cycle_key,selected_book_id,selection_reason) VALUES (1,'2026-01',1,'teste');
        INSERT INTO reading_progress(cycle_id,user_id,current_page,updated_at) VALUES (1,1,100,'2026-01-02');
        DROP TABLE cycle_reviews;
        ALTER TABLE reading_progress DROP COLUMN completed_at;
    """)
    migrate(conn)
    migrate(conn)
    assert conn.execute("SELECT current_page, completed_at FROM reading_progress").fetchone() == (100, "2026-01-02")
    assert conn.execute("SELECT COUNT(*) FROM cycle_reviews").fetchone()[0] == 0
    conn.close()
