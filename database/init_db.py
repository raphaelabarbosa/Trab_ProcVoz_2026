from __future__ import annotations

import argparse
import hashlib
import os
import secrets
import sqlite3
from datetime import date, datetime, timedelta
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
        ("Clube do Sebo Salada de livros", "Um clube de demonstração para testar os fluxos do projeto.", ana_id, invite),
    )
    conn.execute("UPDATE reading_groups SET name=? WHERE invite_code=?", ("Clube do Sebo Salada de livros", invite))
    group_id = conn.execute("SELECT id FROM reading_groups WHERE invite_code=?", (invite,)).fetchone()[0]
    conn.execute("INSERT OR IGNORE INTO group_members(group_id, user_id, role) VALUES (?, ?, 'host')", (group_id, ana_id))
    conn.execute("INSERT OR IGNORE INTO group_members(group_id, user_id, role) VALUES (?, ?, 'member')", (group_id, bruno_id))
    seed_presentation_data(conn)


def seed_presentation_data(conn: sqlite3.Connection) -> None:
    def ensure_user(name: str, email: str) -> int:
        digest, salt = hash_password("demo1234")
        conn.execute(
            "INSERT OR IGNORE INTO users(name, email, password_hash, password_salt) VALUES (?, ?, ?, ?)",
            (name, email, digest, salt),
        )
        return conn.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()[0]

    users = {
        "lia": ensure_user("Lia Martins", "apresentacao@example.com"),
        "bia": ensure_user("Bia Nogueira", "bia.demo@example.com"),
        "caio": ensure_user("Caio Mendes", "caio.demo@example.com"),
        "davi": ensure_user("Davi Rocha", "davi.demo@example.com"),
        "ana": conn.execute("SELECT id FROM users WHERE email='ana@example.com'").fetchone()[0],
        "bruno": conn.execute("SELECT id FROM users WHERE email='bruno@example.com'").fetchone()[0],
    }

    def theme_id(name: str) -> int:
        row = conn.execute("SELECT id FROM themes WHERE name=?", (name,)).fetchone()
        if not row:
            raise RuntimeError(f"Tema de demonstração não encontrado: {name}")
        return row[0]

    themes = {
        name: theme_id(name)
        for name in (
            "Fantasia", "Fantasia urbana", "Mistério", "Suspense", "Ficção científica",
            "Romance", "Aventura", "História", "Literatura brasileira", "Humor",
        )
    }
    preferences = {
        "lia": ("Fantasia", "Mistério", "Romance"),
        "bia": ("Fantasia", "Romance"),
        "caio": ("Ficção científica", "Mistério"),
        "davi": ("Aventura", "Suspense"),
    }
    for user_key, names in preferences.items():
        conn.executemany(
            "INSERT OR IGNORE INTO user_theme_preferences(user_id, theme_id) VALUES (?, ?)",
            [(users[user_key], themes[name]) for name in names],
        )

    book_specs = {
        "blue-city": ("A Cidade das Janelas Azuis", "Lia Martins", 284, ("Fantasia", "Fantasia urbana")),
        "saturn-letters": ("Cartas para Saturno", "Caio Mendes", 318, ("Ficção científica", "Romance")),
        "mist-folio": ("O Arquivo da Neblina", "Bia Nogueira", 236, ("Mistério", "Suspense")),
        "last-lighthouse": ("O Último Farol", "Davi Rocha", 212, ("Mistério", "Aventura")),
        "hours-garden": ("O Jardim das Horas", "Bia Nogueira", 192, ("Romance", "Literatura brasileira")),
        "forgotten-atlas": ("Atlas das Marés Esquecidas", "Lia Martins", 260, ("Aventura", "História")),
        "small-orbits": ("Manual de Pequenas Órbitas", "Caio Mendes", 148, ("Ficção científica", "Humor")),
        "star-cafe": ("Café com Estrelas", "Davi Rocha", 176, ("Romance", "Humor")),
    }
    books: dict[str, int] = {}
    for key, (title, author, page_count, book_themes) in book_specs.items():
        conn.execute(
            """INSERT OR IGNORE INTO books(title, author, page_count, external_source, external_id)
               VALUES (?, ?, ?, 'demo', ?)""",
            (title, author, page_count, f"presentation-{key}"),
        )
        book_id = conn.execute(
            "SELECT id FROM books WHERE external_source='demo' AND external_id=?",
            (f"presentation-{key}",),
        ).fetchone()[0]
        books[key] = book_id
        conn.executemany(
            "INSERT OR IGNORE INTO book_themes(book_id, theme_id) VALUES (?, ?)",
            [(book_id, themes[name]) for name in book_themes],
        )

    def ensure_group(
        name: str,
        description: str,
        host_key: str,
        visibility: str,
        mode: str,
        invite_code: str,
        member_keys: tuple[str, ...],
        fixed_theme: str | None = None,
    ) -> int:
        fixed_theme_id = themes[fixed_theme] if fixed_theme else None
        conn.execute(
            """INSERT OR IGNORE INTO reading_groups
               (name, description, host_user_id, visibility, theme_mode, fixed_theme_id, invite_code)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (name, description, users[host_key], visibility, mode, fixed_theme_id, invite_code),
        )
        group_id = conn.execute(
            "SELECT id FROM reading_groups WHERE invite_code=?", (invite_code,)
        ).fetchone()[0]
        conn.execute("UPDATE reading_groups SET name=?, description=? WHERE id=?", (name, description, group_id))
        if fixed_theme_id:
            conn.execute(
                "INSERT OR IGNORE INTO group_fixed_themes(group_id, theme_id) VALUES (?, ?)",
                (group_id, fixed_theme_id),
            )
        conn.executemany(
            "INSERT OR IGNORE INTO group_members(group_id, user_id, role) VALUES (?, ?, ?)",
            [
                (group_id, users[key], "host" if key == host_key else "member")
                for key in member_keys
            ],
        )
        return group_id

    group_members = {
        "pages": ("lia", "bia", "caio", "ana", "bruno"),
        "mystery": ("bia", "lia", "caio", "davi"),
        "open": ("bruno", "lia", "ana", "davi"),
    }
    groups = {
        "pages": ensure_group(
            "Clube de Processamento de Voz",
            "Clube dos alunos da disciplina de processamento de voz - professor: Fernando Gil",
            "lia", "public", "rotating_match", "APRESENTA-PAGINAS", group_members["pages"],
        ),
        "mystery": ensure_group(
            "Clube da UFRJ",
            "Clube privado",
            "bia", "private", "fixed", "APRESENTA-MISTERIO", group_members["mystery"], "Mistério",
        ),
        "open": ensure_group(
            "Leituras Diversas",
            "Um espaço aberto para escolher qualquer tema e explorar o catálogo.",
            "bruno", "public", "free", "APRESENTA-LIVRE", group_members["open"],
        ),
    }

    today = date.today()
    current_month = today.strftime("%Y-%m")
    previous_month = (today.replace(day=1) - timedelta(days=1)).strftime("%Y-%m")
    now = datetime.now().replace(second=0, microsecond=0)

    def add_cycle(
        group_key: str,
        cycle_key: str,
        book_key: str,
        theme_name: str,
        progress: dict[str, int],
        days_ago: int,
        closed: bool = False,
    ) -> int:
        created_at = (now - timedelta(days=days_ago)).strftime("%Y-%m-%d %H:%M:%S")
        closed_at = (now - timedelta(days=max(1, days_ago - 20))).strftime("%Y-%m-%d %H:%M:%S") if closed else None
        conn.execute(
            """INSERT OR IGNORE INTO reading_cycles
               (group_id, cycle_key, theme_id, selected_book_id, reread_required, selection_reason, created_at, closed_at)
               VALUES (?, ?, ?, ?, 0, ?, ?, ?)""",
            (
                groups[group_key], cycle_key, themes[theme_name], books[book_key],
                "Leitura fictícia criada para demonstrar o funcionamento do clube.",
                created_at, closed_at,
            ),
        )
        cycle_id = conn.execute(
            "SELECT id FROM reading_cycles WHERE group_id=? AND cycle_key=?",
            (groups[group_key], cycle_key),
        ).fetchone()[0]
        for user_key, page in progress.items():
            completed_at = created_at if page == book_specs[book_key][2] else None
            conn.execute(
                """INSERT OR IGNORE INTO reading_progress
                   (cycle_id, user_id, current_page, updated_at, completed_at)
                   VALUES (?, ?, ?, ?, ?)""",
                (cycle_id, users[user_key], page, created_at, completed_at),
            )
            if closed and completed_at:
                conn.execute(
                    """INSERT OR IGNORE INTO user_read_books(user_id, book_id, finished_at)
                       VALUES (?, ?, ?)""",
                    (users[user_key], books[book_key], created_at[:10]),
                )
        return cycle_id

    completed_progress = {
        "pages": {key: book_specs["saturn-letters"][2] for key in group_members["pages"]},
        "mystery": {key: book_specs["mist-folio"][2] for key in group_members["mystery"]},
    }
    old_cycles = {
        "pages": add_cycle(
            "pages", previous_month, "saturn-letters", "Ficção científica",
            completed_progress["pages"], 38, closed=True,
        ),
        "mystery": add_cycle(
            "mystery", previous_month, "mist-folio", "Mistério",
            completed_progress["mystery"], 34, closed=True,
        ),
    }
    add_cycle(
        "pages", current_month, "blue-city", "Fantasia",
        {"lia": 118, "bia": 174, "caio": 92, "ana": 205, "bruno": 61}, 8,
    )
    add_cycle(
        "mystery", current_month, "last-lighthouse", "Mistério",
        {"bia": 78, "lia": 133, "caio": 42, "davi": 101}, 6,
    )
    add_cycle(
        "open", current_month, "hours-garden", "Romance",
        {"bruno": 90, "lia": 56, "ana": 118, "davi": 38}, 5,
    )

    for user_key, book_key, days_ago in (
        ("lia", "saturn-letters", 29),
        ("lia", "mist-folio", 24),
        ("lia", "forgotten-atlas", 16),
        ("lia", "small-orbits", 9),
        ("lia", "star-cafe", 4),
    ):
        conn.execute(
            """INSERT OR IGNORE INTO user_read_books(user_id, book_id, finished_at)
               VALUES (?, ?, ?)""",
            (users[user_key], books[book_key], (today - timedelta(days=days_ago)).isoformat()),
        )

    review_specs = (
        (old_cycles["pages"], "lia", 5, "Uma leitura cheia de ideias. A conversa do clube deixou cada capítulo ainda melhor.", 19),
        (old_cycles["pages"], "bia", 4, "Adorei as possibilidades desse universo e as teorias que surgiram no grupo.", 18),
        (old_cycles["mystery"], "lia", 5, "As pistas foram muito bem espalhadas. Quero reler com as teorias do clube em mente.", 17),
        (old_cycles["mystery"], "caio", 4, "Um mistério envolvente. A leitura em grupo rendeu ótimas hipóteses.", 16),
    )
    for cycle_id, user_key, rating, review_text, days_ago in review_specs:
        updated_at = (now - timedelta(days=days_ago)).strftime("%Y-%m-%d %H:%M:%S")
        conn.execute(
            """INSERT INTO cycle_reviews(cycle_id, user_id, rating, review_text, updated_at)
               VALUES (?, ?, ?, ?, ?)
               ON CONFLICT(cycle_id, user_id) DO UPDATE SET
               rating=excluded.rating, review_text=excluded.review_text, updated_at=excluded.updated_at""",
            (cycle_id, users[user_key], rating, review_text, updated_at),
        )

    def add_message(group_key: str, user_key: str, content: str) -> int:
        row = conn.execute(
            "SELECT id FROM group_messages WHERE group_id=? AND user_id=? AND content=?",
            (groups[group_key], users[user_key], content),
        ).fetchone()
        if row:
            return row[0]
        cursor = conn.execute(
            "INSERT INTO group_messages(group_id, user_id, content) VALUES (?, ?, ?)",
            (groups[group_key], users[user_key], content),
        )
        return cursor.lastrowid

    for user_key, content in (
        ("lia", "Bem-vindos ao nosso espaço! O livro do mês já está escolhido. Como estão as primeiras páginas?"),
        ("bia", "A ambientação me ganhou. Já marquei alguns trechos para a nossa conversa."),
        ("caio", "Estou na página 92 e tenho uma teoria sobre a personagem principal!"),
        ("ana", "Sem spoilers por aqui! Vou atualizar meu progresso depois do trabalho."),
        ("bruno", "Combinado. Deixei uma enquete para escolhermos o horário do encontro."),
    ):
        add_message("pages", user_key, content)

    poll_question = "Qual horário funciona melhor para nosso encontro de leitura?"
    poll_message_id = add_message("pages", "lia", poll_question)
    conn.execute(
        "INSERT OR IGNORE INTO group_polls(group_id, message_id, multiple) VALUES (?, ?, 0)",
        (groups["pages"], poll_message_id),
    )
    poll_id = conn.execute(
        "SELECT id FROM group_polls WHERE message_id=?", (poll_message_id,)
    ).fetchone()[0]
    for option in ("Quarta, 19h", "Sábado, 10h", "Domingo, 16h"):
        if not conn.execute(
            "SELECT 1 FROM group_poll_options WHERE poll_id=? AND text=?", (poll_id, option)
        ).fetchone():
            conn.execute("INSERT INTO group_poll_options(poll_id, text) VALUES (?, ?)", (poll_id, option))
    option_ids = {
        row[1]: row[0]
        for row in conn.execute(
            "SELECT id, text FROM group_poll_options WHERE poll_id=?", (poll_id,)
        ).fetchall()
    }
    for user_key, option in (("lia", "Sábado, 10h"), ("bia", "Sábado, 10h"), ("caio", "Quarta, 19h")):
        conn.execute(
            """INSERT OR IGNORE INTO group_poll_votes(poll_id, option_id, group_id, user_id)
               VALUES (?, ?, ?, ?)""",
            (poll_id, option_ids[option], groups["pages"], users[user_key]),
        )

    event_specs = (
        ("Encontro: páginas e café", "Conversa sobre o livro do mês, sem spoilers além da página 150.", 4),
        ("Roda de recomendações", "Cada pessoa traz uma indicação para a próxima leitura do clube.", 11),
    )
    for title, description, days_ahead in event_specs:
        starts_at = (now + timedelta(days=days_ahead)).replace(hour=18, minute=30).isoformat(timespec="minutes")
        conn.execute(
            """INSERT INTO group_events(group_id, title, description, starts_at)
               SELECT ?, ?, ?, ? WHERE NOT EXISTS (
                   SELECT 1 FROM group_events WHERE group_id=? AND title=?
               )""",
            (groups["pages"], title, description, starts_at, groups["pages"], title),
        )
        event_id = conn.execute(
            "SELECT id FROM group_events WHERE group_id=? AND title=?",
            (groups["pages"], title),
        ).fetchone()[0]
        for user_key, response in (
            ("lia", "going"), ("bia", "going"), ("caio", "maybe"), ("ana", "going"),
        ):
            conn.execute(
                """INSERT OR IGNORE INTO group_event_responses(event_id, group_id, user_id, response)
                   VALUES (?, ?, ?, ?)""",
                (event_id, groups["pages"], users[user_key], response),
            )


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
    tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    schema = (ROOT / "schema.sql").read_text(encoding="utf-8")
    statement = ""
    for line in schema.splitlines(keepends=True):
        statement += line
        if not sqlite3.complete_statement(statement):
            continue
        sql = statement.lstrip()
        statement = ""
        if sql.startswith("CREATE TRIGGER IF NOT EXISTS clear_wishlist_on_read"):
            if "user_read_books" in tables:
                conn.execute(sql)
        elif sql.startswith((
            "CREATE TABLE IF NOT EXISTS group_fixed_themes",
            "CREATE TABLE IF NOT EXISTS group_poll",
            "CREATE TABLE IF NOT EXISTS group_event",
            "CREATE TABLE IF NOT EXISTS user_wishlist",
            "CREATE TABLE IF NOT EXISTS cycle_reviews",
            "CREATE INDEX IF NOT EXISTS idx_group_poll",
            "CREATE INDEX IF NOT EXISTS idx_group_event",
            "CREATE INDEX IF NOT EXISTS idx_cycle_reviews",
        )):
            conn.execute(sql)
    event_columns = {row[1] for row in conn.execute("PRAGMA table_info(group_events)")}
    for name, definition in (
        ("time_zone", "TEXT"),
        ("cycle_id", "INTEGER REFERENCES reading_cycles(id) ON DELETE SET NULL"),
        ("location", "TEXT NOT NULL DEFAULT ''"),
        ("duration_minutes", "INTEGER NOT NULL DEFAULT 60 CHECK(duration_minutes BETWEEN 15 AND 480)"),
        ("canceled_at", "TEXT"),
    ):
        if name not in event_columns:
            conn.execute(f"ALTER TABLE group_events ADD COLUMN {name} {definition}")
    if "themes" in tables:
        conn.execute((ROOT / "themes.sql").read_text(encoding="utf-8"))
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

