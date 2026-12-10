from backend.app.routers.users import router
from tests.test_group_admin import admin_api


def test_wishlist_is_private_and_marking_read_clears_only_that_users_entry(admin_api):
    client, conn, actor, _, host_id, member_id, _, _ = admin_api
    client.app.include_router(router)
    book_id = conn.execute("SELECT id FROM books WHERE title='Próxima leitura'").fetchone()[0]
    base = "/api/users/me/wishlist"
    item = f"{base}/{book_id}"
    assert client.put(f"{base}/999999").status_code == 404
    assert client.put(item).status_code == 204
    assert client.put(item).status_code == 204
    assert [book["id"] for book in client.get(base).json()] == [book_id]

    actor["id"] = member_id
    assert client.get(base).json() == []
    assert client.delete(item).status_code == 204
    assert client.put(item).status_code == 204
    assert client.post(f"/api/users/me/read-books/{book_id}").status_code == 201
    assert client.get(base).json() == []
    assert client.put(item).status_code == 409

    actor["id"] = host_id
    assert [book["id"] for book in client.get(base).json()] == [book_id]
    assert client.delete(item).status_code == 204
    assert client.get(base).json() == []


def test_finishing_a_club_reading_also_clears_wishlist(admin_api):
    client, conn, actor, group_id, _, member_id, _, cycle_id = admin_api
    client.app.include_router(router)
    actor["id"] = member_id
    book_id = conn.execute("SELECT selected_book_id FROM reading_cycles WHERE id=?", (cycle_id,)).fetchone()[0]
    base = "/api/users/me/wishlist"
    assert client.put(f"{base}/{book_id}").status_code == 204
    completed = client.put(f"/api/groups/{group_id}/progress", json={"current_page": 100, "cycle_id": cycle_id})
    assert completed.json()["completed_now"] is True
    assert client.get(base).json() == []
