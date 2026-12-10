from __future__ import annotations

import argparse
import hashlib
import os
import secrets
import sqlite3
from pathlib import Path


ROOT = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get("BOOKCLUB_DB_PATH") or ROOT / "library.db")
SEED_DEMO = os.environ.get("BOOKCLUB_SEED_DEMO", "1") != "0"


def hash_password(password: str, salt_hex: str | None = None) -> tuple[str, str]:
    salt = bytes.fromhex(salt_hex) if salt_hex else secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 200_000)
    return digest.hex(), salt.hex()


def seed_demo_data(conn: sqlite3.Connection) -> None:
    digest, salt = hash_password("demo1234")
    conn.execute(
        "INSERT OR IGNORE INTO users(name, email, password_hash, password_salt) VALUES (?, ?, ?, ?)",
        ("Ana Leitora", "ana@example.com", digest, salt),
    )
    digest2, salt2 = hash_password("demo1234")
    conn.execute(
        "INSERT OR IGNORE INTO users(name, email, password_hash, password_salt) VALUES (?, ?, ?, ?)",
        ("Bruno Página", "bruno@example.com", digest2, salt2),
    )

    ana_id = conn.execute("SELECT id FROM users WHERE email='ana@example.com'").fetchone()[0]
    bruno_id = conn.execute("SELECT id FROM users WHERE email='bruno@example.com'").fetchone()[0]
    fantasia_id = conn.execute("SELECT id FROM themes WHERE name='Fantasia'").fetchone()[0]
    misterio_id = conn.execute("SELECT id FROM themes WHERE name='Mistério'").fetchone()[0]
    sci_id = conn.execute("SELECT id FROM themes WHERE name='Ficção científica'").fetchone()[0]

    conn.execute("INSERT OR IGNORE INTO user_theme_preferences VALUES (?, ?)", (ana_id, fantasia_id))
    conn.execute("INSERT OR IGNORE INTO user_theme_preferences VALUES (?, ?)", (ana_id, misterio_id))
    conn.execute("INSERT OR IGNORE INTO user_theme_preferences VALUES (?, ?)", (bruno_id, sci_id))

    invite = "DEMOCLUBE"
    conn.execute(
        """
        INSERT OR IGNORE INTO reading_groups(name, description, host_user_id, visibility, theme_mode, invite_code)
        VALUES (?, ?, ?, 'public', 'rotating_match', ?)
        """,
        ("Clube Página Aberta", "Um clube de demonstração para testar os fluxos do projeto.", ana_id, invite),
    )
    group_id = conn.execute("SELECT id FROM reading_groups WHERE invite_code=?", (invite,)).fetchone()[0]
    conn.execute("INSERT OR IGNORE INTO group_members(group_id, user_id, role) VALUES (?, ?, 'host')", (group_id, ana_id))
    conn.execute("INSERT OR IGNORE INTO group_members(group_id, user_id, role) VALUES (?, ?, 'member')", (group_id, bruno_id))


def migrate(conn: sqlite3.Connection) -> None:
    cycle_columns = {row[1] for row in conn.execute("PRAGMA table_info(reading_cycles)").fetchall()}
    if cycle_columns and "closed_at" not in cycle_columns:
        conn.execute("ALTER TABLE reading_cycles ADD COLUMN closed_at TEXT")

    progress_columns = {row[1] for row in conn.execute("PRAGMA table_info(reading_progress)").fetchall()}
    if progress_columns and "completed_at" not in progress_columns:
        conn.execute("ALTER TABLE reading_progress ADD COLUMN completed_at TEXT")
        conn.execute("""UPDATE reading_progress SET completed_at=updated_at
                        WHERE current_page >= (SELECT b.page_count FROM reading_cycles c
                          JOIN books b ON b.id=c.selected_book_id WHERE c.id=reading_progress.cycle_id)""")

    group_columns = {row[1] for row in conn.execute("PRAGMA table_info(reading_groups)").fetchall()}
    if group_columns and "chat_enabled" not in group_columns:
        conn.execute("ALTER TABLE reading_groups ADD COLUMN chat_enabled INTEGER NOT NULL DEFAULT 1 CHECK(chat_enabled IN (0, 1))")
    member_columns = {row[1] for row in conn.execute("PRAGMA table_info(group_members)").fetchall()}
    if member_columns and "chat_muted" not in member_columns:
        conn.execute("ALTER TABLE group_members ADD COLUMN chat_muted INTEGER NOT NULL DEFAULT 0 CHECK(chat_muted IN (0, 1))")

    conn.execute("""CREATE TABLE IF NOT EXISTS group_messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        group_id INTEGER NOT NULL REFERENCES reading_groups(id) ON DELETE CASCADE,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        content TEXT NOT NULL CHECK(length(trim(content)) BETWEEN 1 AND 1000),
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )""")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_group_messages_recent ON group_messages(group_id, id)")
    # Keep the new tables identical for fresh databases and existing installations.
    schema = (ROOT / "schema.sql").read_text(encoding="utf-8")
    for statement in schema.split(";"):
        if statement.strip().startswith((
            "CREATE TABLE IF NOT EXISTS group_fixed_themes",
            "CREATE TABLE IF NOT EXISTS group_poll",
            "CREATE TABLE IF NOT EXISTS group_event",
            "CREATE TABLE IF NOT EXISTS cycle_reviews",
            "CREATE INDEX IF NOT EXISTS idx_group_poll",
            "CREATE INDEX IF NOT EXISTS idx_group_event",
            "CREATE INDEX IF NOT EXISTS idx_cycle_reviews",
        )):
            conn.execute(statement)
    if {"id", "theme_mode", "fixed_theme_id"} <= group_columns:
        conn.execute("""INSERT OR IGNORE INTO group_fixed_themes(group_id, theme_id)
                        SELECT id, fixed_theme_id FROM reading_groups
                        WHERE theme_mode='fixed' AND fixed_theme_id IS NOT NULL""")


def initialize(reset: bool = False) -> None:
    if reset and DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.executescript((ROOT / "schema.sql").read_text(encoding="utf-8"))
        migrate(conn)
        conn.executescript((ROOT / "seed.sql").read_text(encoding="utf-8"))
        if SEED_DEMO:
            seed_demo_data(conn)
        conn.commit()
    finally:
        conn.close()
    print(f"Banco pronto em {DB_PATH}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--reset", action="store_true", help="Recria o banco do zero")
    args = parser.parse_args()
    initialize(reset=args.reset)

