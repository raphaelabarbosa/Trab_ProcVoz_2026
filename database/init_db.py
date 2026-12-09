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
    conn.execute("INSERT OR IGNORE INTO group_members VALUES (?, ?, 'host', CURRENT_TIMESTAMP)", (group_id, ana_id))
    conn.execute("INSERT OR IGNORE INTO group_members VALUES (?, ?, 'member', CURRENT_TIMESTAMP)", (group_id, bruno_id))


def migrate(conn: sqlite3.Connection) -> None:
    cycle_columns = {row[1] for row in conn.execute("PRAGMA table_info(reading_cycles)").fetchall()}
    if cycle_columns and "closed_at" not in cycle_columns:
        conn.execute("ALTER TABLE reading_cycles ADD COLUMN closed_at TEXT")

    conn.execute("""CREATE TABLE IF NOT EXISTS group_messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        group_id INTEGER NOT NULL REFERENCES reading_groups(id) ON DELETE CASCADE,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        content TEXT NOT NULL CHECK(length(trim(content)) BETWEEN 1 AND 1000),
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )""")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_group_messages_recent ON group_messages(group_id, id)")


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

