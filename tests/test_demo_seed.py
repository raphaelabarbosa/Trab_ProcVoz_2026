import sqlite3

from database import init_db
from backend.app.security import verify_password


def test_presentation_demo_seed_is_repeatable_and_populates_features(tmp_path, monkeypatch):
    database_path = tmp_path / "presentation.db"
    monkeypatch.setattr(init_db, "DB_PATH", database_path)
    monkeypatch.setattr(init_db, "SEED_DEMO", True)

    init_db.initialize(reset=True)
    conn = sqlite3.connect(database_path)
    conn.execute(
        "UPDATE reading_groups SET name='Clube das Páginas Vivas' WHERE invite_code='APRESENTA-PAGINAS'"
    )
    conn.commit()
    conn.close()
    init_db.initialize()

    conn = sqlite3.connect(database_path)
    conn.row_factory = sqlite3.Row
    try:
        user = conn.execute(
            "SELECT id, password_hash, password_salt FROM users WHERE email='apresentacao@example.com'"
        ).fetchone()
        assert user
        assert verify_password("demo1234", user["password_hash"], user["password_salt"])

        assert conn.execute(
            "SELECT COUNT(*) FROM group_members WHERE user_id=?", (user["id"],)
        ).fetchone()[0] == 3
        assert conn.execute(
            "SELECT COUNT(*) FROM user_read_books WHERE user_id=?", (user["id"],)
        ).fetchone()[0] >= 5
        assert conn.execute(
            "SELECT COUNT(*) FROM cycle_reviews WHERE user_id=?", (user["id"],)
        ).fetchone()[0] == 2
        assert conn.execute("SELECT COUNT(*) FROM group_events").fetchone()[0] == 2
        assert conn.execute("SELECT COUNT(*) FROM group_polls").fetchone()[0] == 1
        assert conn.execute("SELECT COUNT(*) FROM group_poll_votes").fetchone()[0] == 3
        assert conn.execute(
            "SELECT COUNT(*) FROM group_messages WHERE group_id IN "
            "(SELECT id FROM reading_groups WHERE invite_code='APRESENTA-PAGINAS')"
        ).fetchone()[0] == 6
        assert conn.execute(
            "SELECT COUNT(*) FROM reading_groups WHERE invite_code LIKE 'APRESENTA-%'"
        ).fetchone()[0] == 3
        assert conn.execute(
            "SELECT name FROM reading_groups WHERE invite_code='APRESENTA-PAGINAS'"
        ).fetchone()[0] == "Clube de Processamento de Voz"
        assert conn.execute(
            "SELECT name FROM reading_groups WHERE invite_code='APRESENTA-LIVRE'"
        ).fetchone()[0] == "Leituras Diversas"
        assert conn.execute(
            "SELECT name FROM reading_groups WHERE invite_code='APRESENTA-MISTERIO'"
        ).fetchone()[0] == "Clube da UFRJ"
        assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
    finally:
        conn.close()
