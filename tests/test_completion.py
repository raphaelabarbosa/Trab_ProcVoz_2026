import sqlite3
import pytest
from fastapi import HTTPException

from backend.app.routers.groups import group_detail, select_cycle, selection_preview, update_progress
from backend.app.schemas import CycleSelectInput, ProgressInput
from backend.app.services.selection import preview_selection
from tests.test_selection import add_book, db, prepare_group


@pytest.fixture
def reading():
    conn = db()
    group_id, host_id, member_id = prepare_group(conn)
    theme_id = conn.execute("SELECT id FROM themes").fetchone()[0]
    book_id = add_book(conn, theme_id, "Livro do mês")
    add_book(conn, theme_id, "Próxima leitura")
    host = conn.execute("SELECT * FROM users WHERE id=?", (host_id,)).fetchone()
    select_cycle(group_id, CycleSelectInput(book_id=book_id), user=host, conn=conn)
    yield conn, group_id, host, member_id, book_id
    conn.close()


def test_last_page_records_history_and_excludes_book_from_next_selection(reading):
    conn, group_id, host, _, book_id = reading
    partial = update_progress(group_id, ProgressInput(current_page=99), user=host, conn=conn)
    assert partial["completed_now"] is False
    assert conn.execute("SELECT COUNT(*) FROM user_read_books").fetchone()[0] == 0

    result = update_progress(group_id, ProgressInput(current_page=100), user=host, conn=conn)
    assert result["completed_now"] is True
    assert result["progress"][0]["percentage"] == 100
    history = conn.execute("SELECT * FROM user_read_books").fetchone()
    assert history["user_id"] == host["id"]
    assert history["book_id"] == book_id
    assert history["finished_at"]
    assert book_id not in {b["id"] for b in preview_selection(conn, group_id).candidates}


def test_repeated_completion_preserves_history_without_repeated_celebration(reading):
    conn, group_id, host, _, book_id = reading
    conn.execute("INSERT INTO user_read_books VALUES (?, ?, '2020-01-01')", (host["id"], book_id))
    conn.commit()
    for page in (100, 90, 100):
        result = update_progress(group_id, ProgressInput(current_page=page), user=host, conn=conn)
        assert result["completed_now"] is False
    assert conn.execute("SELECT finished_at FROM user_read_books").fetchone()[0] == "2020-01-01"


def test_invalid_progress_does_not_record_history(reading):
    conn, group_id, host, _, _ = reading
    with pytest.raises(HTTPException) as exc:
        update_progress(group_id, ProgressInput(current_page=101), user=host, conn=conn)
    assert exc.value.status_code == 422
    assert conn.execute("SELECT COUNT(*) FROM user_read_books").fetchone()[0] == 0


def test_history_failure_rolls_back_progress(reading):
    conn, group_id, host, _, _ = reading
    conn.execute("""CREATE TRIGGER reject_history BEFORE INSERT ON user_read_books
                    BEGIN SELECT RAISE(ABORT, 'test failure'); END""")
    conn.commit()
    with pytest.raises(sqlite3.IntegrityError):
        update_progress(group_id, ProgressInput(current_page=100), user=host, conn=conn)
    assert conn.execute("SELECT MAX(current_page) FROM reading_progress").fetchone()[0] == 0


def finish_everyone(conn, group_id, host, member_id):
    update_progress(group_id, ProgressInput(current_page=100), user=host, conn=conn)
    member = conn.execute("SELECT * FROM users WHERE id=?", (member_id,)).fetchone()
    return update_progress(group_id, ProgressInput(current_page=100), user=member, conn=conn)


def test_next_reading_is_blocked_until_every_member_finishes(reading):
    conn, group_id, host, _, _ = reading
    result = update_progress(group_id, ProgressInput(current_page=100), user=host, conn=conn)
    assert result["all_finished"] is False
    for operation in (
        lambda: selection_preview(group_id, user=host, conn=conn),
        lambda: select_cycle(group_id, CycleSelectInput(), user=host, conn=conn),
    ):
        with pytest.raises(HTTPException) as exc:
            operation()
        assert exc.value.status_code == 409
    assert conn.execute("SELECT COUNT(*) FROM reading_cycles").fetchone()[0] == 1


def test_next_reading_starts_in_same_month_and_preserves_previous_progress(reading):
    conn, group_id, host, member_id, book_id = reading
    previous = finish_everyone(conn, group_id, host, member_id)
    assert previous["all_finished"] is True
    preview = selection_preview(group_id, user=host, conn=conn)
    assert book_id not in {book["id"] for book in preview["candidates"]}
    following = select_cycle(
        group_id,
        CycleSelectInput(book_id=preview["candidates"][0]["id"], expected_cycle_id=previous["id"]),
        user=host, conn=conn,
    )
    assert following["cycle_key"] == previous["cycle_key"] + "-2"
    assert following["all_finished"] is False
    assert all(item["current_page"] == 0 for item in following["progress"])
    detail = group_detail(group_id, user=host, conn=conn)
    assert detail["current_cycle"]["id"] == following["id"]
    assert [cycle["id"] for cycle in detail["history"]] == [following["id"], previous["id"]]
    assert all(item["current_page"] == 100 for item in detail["history"][1]["progress"])

    with pytest.raises(HTTPException) as exc:
        update_progress(group_id, ProgressInput(current_page=100, cycle_id=previous["id"]), user=host, conn=conn)
    assert exc.value.status_code == 409
    result = update_progress(group_id, ProgressInput(current_page=12, cycle_id=following["id"]), user=host, conn=conn)
    assert result["id"] == following["id"]
    assert result["progress"][0]["current_page"] == 12


def test_stale_confirmation_cannot_skip_a_cycle_even_after_everyone_finishes_again(reading):
    conn, group_id, host, member_id, _ = reading
    previous = finish_everyone(conn, group_id, host, member_id)
    following = select_cycle(group_id, CycleSelectInput(expected_cycle_id=previous["id"]), user=host, conn=conn)
    finish_everyone(conn, group_id, host, member_id)
    with pytest.raises(HTTPException) as exc:
        select_cycle(group_id, CycleSelectInput(expected_cycle_id=previous["id"]), user=host, conn=conn)
    assert exc.value.status_code == 409
    third = select_cycle(group_id, CycleSelectInput(expected_cycle_id=following["id"]), user=host, conn=conn)
    assert third["cycle_key"].endswith("-3")


def test_member_cannot_start_next_reading(reading):
    conn, group_id, host, member_id, _ = reading
    finish_everyone(conn, group_id, host, member_id)
    member = conn.execute("SELECT * FROM users WHERE id=?", (member_id,)).fetchone()
    with pytest.raises(HTTPException) as exc:
        select_cycle(group_id, CycleSelectInput(), user=member, conn=conn)
    assert exc.value.status_code == 403
