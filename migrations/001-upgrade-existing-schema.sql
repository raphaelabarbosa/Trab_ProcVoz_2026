USE book_club;

-- One-time migration from the original MySQL model in init/01-squema.sql.
-- Back up the database before running this file.

ALTER TABLE `User`
  ADD COLUMN user_password_salt VARCHAR(64) NOT NULL DEFAULT '' AFTER user_password_hash,
  ADD COLUMN user_updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP AFTER user_RegData;

ALTER TABLE Author
  MODIFY COLUMN author_name VARCHAR(255) NOT NULL;

CREATE TEMPORARY TABLE migration_author_names AS
SELECT author_name, MIN(author_id) AS keep_id
FROM Author
GROUP BY author_name;

INSERT IGNORE INTO Book_Authors (book_id, author_id)
SELECT ba.book_id, n.keep_id
FROM Book_Authors ba
JOIN Author a ON a.author_id = ba.author_id
JOIN migration_author_names n ON n.author_name = a.author_name
WHERE ba.author_id <> n.keep_id;

DELETE ba
FROM Book_Authors ba
JOIN Author a ON a.author_id = ba.author_id
JOIN migration_author_names n ON n.author_name = a.author_name
WHERE ba.author_id <> n.keep_id;

DELETE a
FROM Author a
JOIN migration_author_names n ON n.author_name = a.author_name
WHERE a.author_id <> n.keep_id;

DROP TEMPORARY TABLE migration_author_names;

ALTER TABLE Author
  ADD UNIQUE KEY uq_author_name (author_name);

ALTER TABLE Publisher
  MODIFY COLUMN publi_name VARCHAR(255) NOT NULL;

ALTER TABLE Books
  MODIFY COLUMN book_name VARCHAR(300) NOT NULL,
  MODIFY COLUMN publi_id INT NULL,
  ADD COLUMN page_count INT NOT NULL DEFAULT 1 AFTER publi_id,
  ADD COLUMN isbn VARCHAR(32) NULL AFTER page_count,
  ADD COLUMN cover_url VARCHAR(800) NULL AFTER isbn,
  ADD COLUMN external_source VARCHAR(80) NULL AFTER cover_url,
  ADD COLUMN external_id VARCHAR(100) NULL AFTER external_source,
  ADD COLUMN created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP AFTER external_id,
  ADD UNIQUE KEY uq_book_external (external_source, external_id);

ALTER TABLE User_Book_History
  ADD COLUMN finished_at DATE NULL AFTER book_id;

UPDATE Club
SET club_description = ''
WHERE club_description IS NULL;

ALTER TABLE Club
  MODIFY COLUMN club_name VARCHAR(100) NOT NULL,
  MODIFY COLUMN club_description VARCHAR(600) NOT NULL DEFAULT '',
  MODIFY COLUMN club_visibility VARCHAR(10) NOT NULL DEFAULT 'PUBLIC',
  ADD COLUMN theme_mode ENUM('free','fixed','rotating_match') NOT NULL DEFAULT 'free',
  ADD COLUMN fixed_theme_id INT NULL,
  ADD COLUMN invite_code VARCHAR(32) NULL;

UPDATE Club
SET club_visibility = LOWER(club_visibility);

ALTER TABLE Club
  MODIFY COLUMN club_visibility ENUM('public','private') NOT NULL DEFAULT 'public',
  ADD UNIQUE KEY uq_club_invite_code (invite_code),
  ADD CONSTRAINT fk_club_theme FOREIGN KEY (fixed_theme_id) REFERENCES Genres (genres_id);

ALTER TABLE Club_Member
  MODIFY COLUMN member_role VARCHAR(10) NOT NULL DEFAULT 'MEMBER';

UPDATE Club_Member
SET member_role = LOWER(member_role);

ALTER TABLE Club_Member
  MODIFY COLUMN member_role ENUM('host','member') NOT NULL DEFAULT 'member',
  ADD KEY idx_club_members_user (user_id, club_id);

ALTER TABLE Reading_Cycle
  ADD COLUMN cycle_key CHAR(7) NULL AFTER book_id,
  ADD COLUMN theme_id INT NULL AFTER cycle_key,
  ADD COLUMN reread_required TINYINT(1) NOT NULL DEFAULT 0 AFTER theme_id,
  ADD COLUMN selection_reason TEXT NULL AFTER reread_required;

UPDATE Reading_Cycle
SET cycle_key = DATE_FORMAT(created_at, '%Y-%m'),
    selection_reason = ''
WHERE cycle_key IS NULL;

ALTER TABLE Reading_Cycle
  MODIFY COLUMN cycle_key CHAR(7) NOT NULL,
  MODIFY COLUMN selection_reason TEXT NOT NULL,
  ADD KEY idx_club_cycle_key (club_id, cycle_key),
  ADD CONSTRAINT fk_rc_theme FOREIGN KEY (theme_id) REFERENCES Genres (genres_id);

CREATE TABLE Sessions (
  token_hash CHAR(64) PRIMARY KEY,
  user_id INT NOT NULL,
  expires_at DATETIME NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  KEY idx_sessions_expiration (expires_at),
  CONSTRAINT fk_sessions_user FOREIGN KEY (user_id) REFERENCES `User` (user_id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE Reading_Progress (
  readingCycle_id INT NOT NULL,
  user_id INT NOT NULL,
  current_page INT NOT NULL DEFAULT 0,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (readingCycle_id, user_id),
  CONSTRAINT chk_progress_page CHECK (current_page >= 0),
  CONSTRAINT fk_progress_cycle FOREIGN KEY (readingCycle_id)
    REFERENCES Reading_Cycle (readingCycle_id) ON DELETE CASCADE,
  CONSTRAINT fk_progress_user FOREIGN KEY (user_id)
    REFERENCES `User` (user_id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE OR REPLACE VIEW users AS
SELECT user_id AS id, user_name AS name, user_email AS email,
       user_password_hash AS password_hash, user_password_salt AS password_salt,
       user_RegData AS created_at, user_updated_at AS updated_at
FROM `User`;

CREATE OR REPLACE VIEW themes AS
SELECT genres_id AS id, genres_name AS name FROM Genres;

CREATE OR REPLACE VIEW books AS
SELECT b.book_id AS id, b.book_name AS title,
       (SELECT GROUP_CONCAT(a.author_name ORDER BY a.author_name SEPARATOR ', ')
        FROM Book_Authors ba JOIN Author a ON a.author_id = ba.author_id
        WHERE ba.book_id = b.book_id) AS author,
       b.page_count, b.isbn, b.cover_url, b.external_source, b.external_id, b.created_at
FROM Books b;

CREATE OR REPLACE VIEW book_themes AS
SELECT bookGenres_id AS id, book_id, genres_id AS theme_id FROM Book_Genres;

CREATE OR REPLACE VIEW user_theme_preferences AS
SELECT userInterest_id AS id, user_id, genres_id AS theme_id FROM User_Interest;

CREATE OR REPLACE VIEW user_read_books AS
SELECT userBookHist_id AS id, user_id, book_id, finished_at FROM User_Book_History;

CREATE OR REPLACE VIEW reading_groups AS
SELECT club_id AS id, club_name AS name, club_description AS description,
       host_user_id, club_visibility AS visibility, theme_mode,
       fixed_theme_id, invite_code, club_created_at AS created_at
FROM Club;

CREATE OR REPLACE VIEW group_members AS
SELECT clubMember_id AS id, club_id AS group_id, user_id, member_role AS role, joined_at
FROM Club_Member WHERE member_status = 'ACTIVE';

CREATE OR REPLACE VIEW reading_cycles AS
SELECT readingCycle_id AS id, club_id AS group_id, cycle_key, theme_id,
       book_id AS selected_book_id, reread_required, selection_reason, created_at, draw_id
FROM Reading_Cycle;

CREATE OR REPLACE VIEW reading_progress AS
SELECT readingCycle_id AS cycle_id, user_id, current_page, updated_at
FROM Reading_Progress;

CREATE OR REPLACE VIEW sessions AS
SELECT token_hash, user_id, expires_at, created_at FROM Sessions;
