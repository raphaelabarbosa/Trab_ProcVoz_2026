PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    password_salt TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    expires_at TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS themes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS user_theme_preferences (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    theme_id INTEGER NOT NULL REFERENCES themes(id) ON DELETE CASCADE,
    PRIMARY KEY (user_id, theme_id)
);

CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    page_count INTEGER NOT NULL CHECK(page_count > 0),
    isbn TEXT,
    cover_url TEXT,
    external_source TEXT,
    external_id TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(external_source, external_id)
);

CREATE TABLE IF NOT EXISTS book_themes (
    book_id INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    theme_id INTEGER NOT NULL REFERENCES themes(id) ON DELETE CASCADE,
    PRIMARY KEY (book_id, theme_id)
);

CREATE TABLE IF NOT EXISTS user_read_books (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    book_id INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    finished_at TEXT,
    PRIMARY KEY (user_id, book_id)
);

CREATE TABLE IF NOT EXISTS user_wishlist (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    book_id INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    added_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id, book_id)
);

CREATE TRIGGER IF NOT EXISTS clear_wishlist_on_read
AFTER INSERT ON user_read_books
BEGIN
    DELETE FROM user_wishlist WHERE user_id=NEW.user_id AND book_id=NEW.book_id;
END;

CREATE TABLE IF NOT EXISTS reading_groups (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    host_user_id INTEGER NOT NULL REFERENCES users(id),
    visibility TEXT NOT NULL CHECK(visibility IN ('public', 'private')),
    theme_mode TEXT NOT NULL CHECK(theme_mode IN ('free', 'fixed', 'rotating_match')),
    fixed_theme_id INTEGER REFERENCES themes(id),
    invite_code TEXT UNIQUE,
    chat_enabled INTEGER NOT NULL DEFAULT 1 CHECK(chat_enabled IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK(theme_mode <> 'fixed' OR fixed_theme_id IS NOT NULL)
);

CREATE TABLE IF NOT EXISTS group_fixed_themes (
    group_id INTEGER NOT NULL REFERENCES reading_groups(id) ON DELETE CASCADE,
    theme_id INTEGER NOT NULL REFERENCES themes(id),
    PRIMARY KEY (group_id, theme_id)
);

CREATE TABLE IF NOT EXISTS group_members (
    group_id INTEGER NOT NULL REFERENCES reading_groups(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role TEXT NOT NULL CHECK(role IN ('host', 'member')),
    joined_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    chat_muted INTEGER NOT NULL DEFAULT 0 CHECK(chat_muted IN (0, 1)),
    PRIMARY KEY (group_id, user_id)
);

CREATE TABLE IF NOT EXISTS group_messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    group_id INTEGER NOT NULL REFERENCES reading_groups(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    content TEXT NOT NULL CHECK(length(trim(content)) BETWEEN 1 AND 1000),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS group_polls (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    group_id INTEGER NOT NULL REFERENCES reading_groups(id) ON DELETE CASCADE,
    message_id INTEGER NOT NULL UNIQUE REFERENCES group_messages(id) ON DELETE CASCADE,
    multiple INTEGER NOT NULL DEFAULT 0 CHECK(multiple IN (0, 1))
);

CREATE TABLE IF NOT EXISTS group_poll_options (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    poll_id INTEGER NOT NULL REFERENCES group_polls(id) ON DELETE CASCADE,
    text TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS group_poll_votes (
    poll_id INTEGER NOT NULL REFERENCES group_polls(id) ON DELETE CASCADE,
    option_id INTEGER NOT NULL REFERENCES group_poll_options(id) ON DELETE CASCADE,
    group_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    PRIMARY KEY (option_id, user_id),
    FOREIGN KEY (group_id, user_id) REFERENCES group_members(group_id, user_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS group_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    group_id INTEGER NOT NULL REFERENCES reading_groups(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    starts_at TEXT NOT NULL,
    time_zone TEXT,
    cycle_id INTEGER REFERENCES reading_cycles(id) ON DELETE SET NULL,
    location TEXT NOT NULL DEFAULT '',
    duration_minutes INTEGER NOT NULL DEFAULT 60 CHECK(duration_minutes BETWEEN 15 AND 480),
    canceled_at TEXT
);

CREATE TABLE IF NOT EXISTS group_event_responses (
    event_id INTEGER NOT NULL REFERENCES group_events(id) ON DELETE CASCADE,
    group_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    response TEXT NOT NULL CHECK(response IN ('going', 'not_going', 'maybe')),
    PRIMARY KEY (event_id, user_id),
    FOREIGN KEY (group_id, user_id) REFERENCES group_members(group_id, user_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS reading_cycles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    group_id INTEGER NOT NULL REFERENCES reading_groups(id) ON DELETE CASCADE,
    cycle_key TEXT NOT NULL,
    theme_id INTEGER REFERENCES themes(id),
    selected_book_id INTEGER NOT NULL REFERENCES books(id),
    reread_required INTEGER NOT NULL DEFAULT 0 CHECK(reread_required IN (0, 1)),
    selection_reason TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    closed_at TEXT,
    UNIQUE(group_id, cycle_key)
);

CREATE TABLE IF NOT EXISTS reading_progress (
    cycle_id INTEGER NOT NULL REFERENCES reading_cycles(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    current_page INTEGER NOT NULL DEFAULT 0 CHECK(current_page >= 0),
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    completed_at TEXT,
    PRIMARY KEY (cycle_id, user_id)
);

CREATE TABLE IF NOT EXISTS cycle_reviews (
    cycle_id INTEGER NOT NULL REFERENCES reading_cycles(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
    review_text TEXT NOT NULL DEFAULT '' CHECK(length(review_text) <= 2000),
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (cycle_id, user_id)
);

CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
CREATE INDEX IF NOT EXISTS idx_book_themes_theme ON book_themes(theme_id, book_id);
CREATE INDEX IF NOT EXISTS idx_user_read_books_book ON user_read_books(book_id, user_id);
CREATE INDEX IF NOT EXISTS idx_group_members_user ON group_members(user_id, group_id);
CREATE INDEX IF NOT EXISTS idx_group_messages_recent ON group_messages(group_id, id);
CREATE INDEX IF NOT EXISTS idx_group_polls_group ON group_polls(group_id, id);
CREATE INDEX IF NOT EXISTS idx_group_poll_options_poll ON group_poll_options(poll_id, id);
CREATE INDEX IF NOT EXISTS idx_group_poll_votes_poll ON group_poll_votes(poll_id, user_id);
CREATE INDEX IF NOT EXISTS idx_group_events_group ON group_events(group_id, starts_at, id);
CREATE INDEX IF NOT EXISTS idx_cycles_group ON reading_cycles(group_id, cycle_key);
CREATE INDEX IF NOT EXISTS idx_cycle_reviews_user ON cycle_reviews(user_id, cycle_id);

