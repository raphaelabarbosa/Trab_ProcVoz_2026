
CREATE TABLE User (
  user_id             INT AUTO_INCREMENT PRIMARY KEY,
  user_name           VARCHAR(45)  NOT NULL,
  user_lastName       VARCHAR(45)  NOT NULL,
  user_email          VARCHAR(100) NOT NULL UNIQUE,
  user_nick           VARCHAR(45)  NOT NULL UNIQUE,
  user_password_hash  VARCHAR(255) NOT NULL,
  user_RegData        DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE Genres (
  genres_id    INT AUTO_INCREMENT PRIMARY KEY,
  genres_name  VARCHAR(45) NOT NULL UNIQUE
) ENGINE=InnoDB;

CREATE TABLE Author (
  author_id    INT AUTO_INCREMENT PRIMARY KEY,
  author_name  VARCHAR(45) NOT NULL
) ENGINE=InnoDB;

CREATE TABLE Publisher (
  publi_id    INT AUTO_INCREMENT PRIMARY KEY,
  publi_name  VARCHAR(45) NOT NULL
) ENGINE=InnoDB;

CREATE TABLE Books (
  book_id    INT AUTO_INCREMENT PRIMARY KEY,
  book_name  VARCHAR(45) NOT NULL,
  publi_id   INT NOT NULL,
  CONSTRAINT fk_books_publisher
    FOREIGN KEY (publi_id) REFERENCES Publisher (publi_id)
) ENGINE=InnoDB;

CREATE TABLE Book_Genres (
  bookGenres_id  INT AUTO_INCREMENT PRIMARY KEY,
  book_id        INT NOT NULL,
  genres_id      INT NOT NULL,
  UNIQUE KEY uq_book_genre (book_id, genres_id),
  CONSTRAINT fk_bg_book   FOREIGN KEY (book_id)   REFERENCES Books (book_id)    ON DELETE CASCADE,
  CONSTRAINT fk_bg_genres FOREIGN KEY (genres_id) REFERENCES Genres (genres_id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE Book_Authors (
  bookAuths_id  INT AUTO_INCREMENT PRIMARY KEY,
  book_id       INT NOT NULL,
  author_id     INT NOT NULL,
  UNIQUE KEY uq_book_author (book_id, author_id),
  CONSTRAINT fk_ba_book   FOREIGN KEY (book_id)   REFERENCES Books (book_id)    ON DELETE CASCADE,
  CONSTRAINT fk_ba_author FOREIGN KEY (author_id) REFERENCES Author (author_id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE User_Interest (
  userInterest_id  INT AUTO_INCREMENT PRIMARY KEY,
  user_id          INT NOT NULL,
  genres_id        INT NOT NULL,
  UNIQUE KEY uq_user_interest (user_id, genres_id),
  CONSTRAINT fk_ui_user   FOREIGN KEY (user_id)   REFERENCES `User` (user_id)   ON DELETE CASCADE,
  CONSTRAINT fk_ui_genres FOREIGN KEY (genres_id) REFERENCES Genres (genres_id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE User_Book_History (
  userBookHist_id  INT AUTO_INCREMENT PRIMARY KEY,
  user_id          INT NOT NULL,
  book_id          INT NOT NULL,
  UNIQUE KEY uq_user_book (user_id, book_id),
  CONSTRAINT fk_ubh_user FOREIGN KEY (user_id) REFERENCES `User` (user_id) ON DELETE CASCADE,
  CONSTRAINT fk_ubh_book FOREIGN KEY (book_id) REFERENCES Books (book_id)  ON DELETE CASCADE
) ENGINE=InnoDB;

------------------------------------------------------------------------------------------------

CREATE TABLE Club (
  club_id           INT AUTO_INCREMENT PRIMARY KEY,
  club_name         VARCHAR(80)  NOT NULL,
  club_description  VARCHAR(500),
  club_visibility   ENUM('PUBLIC','PRIVATE') NOT NULL DEFAULT 'PUBLIC',
  host_user_id      INT NOT NULL,
  club_created_at   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_club_host FOREIGN KEY (host_user_id) REFERENCES `User` (user_id)
) ENGINE=InnoDB;

CREATE TABLE Club_Member (
  clubMember_id  INT AUTO_INCREMENT PRIMARY KEY,
  club_id        INT NOT NULL,
  user_id        INT NOT NULL,
  member_role    ENUM('HOST','MEMBER') NOT NULL DEFAULT 'MEMBER',
  member_status  ENUM('ACTIVE','LEFT','REMOVED') NOT NULL DEFAULT 'ACTIVE',
  joined_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uq_club_user (club_id, user_id),
  CONSTRAINT fk_cm_club FOREIGN KEY (club_id) REFERENCES Club (club_id)  ON DELETE CASCADE,
  CONSTRAINT fk_cm_user FOREIGN KEY (user_id) REFERENCES `User` (user_id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE Join_Request (
  joinRequest_id     INT AUTO_INCREMENT PRIMARY KEY,
  club_id            INT NOT NULL,
  user_id            INT NOT NULL,
  request_status     ENUM('PENDING','APPROVED','REJECTED','CANCELLED') NOT NULL DEFAULT 'PENDING',
  requested_at       DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  decided_at         DATETIME NULL,
  decided_by_user_id INT NULL,
  CONSTRAINT fk_jr_club    FOREIGN KEY (club_id)            REFERENCES Club (club_id)   ON DELETE CASCADE,
  CONSTRAINT fk_jr_user    FOREIGN KEY (user_id)            REFERENCES `User` (user_id) ON DELETE CASCADE,
  CONSTRAINT fk_jr_decider FOREIGN KEY (decided_by_user_id) REFERENCES `User` (user_id)
) ENGINE=InnoDB;

CREATE TABLE Invitation (
  invitation_id      INT AUTO_INCREMENT PRIMARY KEY,
  club_id            INT NOT NULL,
  invited_user_id    INT NOT NULL,
  invited_by_user_id INT NOT NULL,
  invitation_status  ENUM('PENDING','ACCEPTED','DECLINED','EXPIRED','CANCELLED') NOT NULL DEFAULT 'PENDING',
  created_at         DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  responded_at       DATETIME NULL,
  CONSTRAINT fk_inv_club    FOREIGN KEY (club_id)            REFERENCES Club (club_id)   ON DELETE CASCADE,
  CONSTRAINT fk_inv_invited FOREIGN KEY (invited_user_id)    REFERENCES `User` (user_id) ON DELETE CASCADE,
  CONSTRAINT fk_inv_by      FOREIGN KEY (invited_by_user_id) REFERENCES `User` (user_id)
) ENGINE=InnoDB;

-------------------------------------------------------------------------------------------------------------------------

CREATE TABLE Draw (
  draw_id             INT AUTO_INCREMENT PRIMARY KEY,
  club_id             INT NOT NULL,
  requested_by_member INT NOT NULL,
  draw_status         ENUM('SUCCESS','FAILED') NOT NULL,
  drawn_book_id       INT NULL,              -- NULL quando o sorteio falha
  draw_notes          VARCHAR(255) NULL,     -- motivo da falha, se houver
  drawn_at            DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_draw_club   FOREIGN KEY (club_id)             REFERENCES Club (club_id)             ON DELETE CASCADE,
  CONSTRAINT fk_draw_member FOREIGN KEY (requested_by_member) REFERENCES Club_Member (clubMember_id),
  CONSTRAINT fk_draw_book   FOREIGN KEY (drawn_book_id)       REFERENCES Books (book_id)
) ENGINE=InnoDB;

CREATE TABLE Reading_Cycle (
  readingCycle_id  INT AUTO_INCREMENT PRIMARY KEY,
  club_id          INT NOT NULL,
  draw_id          INT NOT NULL UNIQUE,   
  book_id          INT NOT NULL,
  cycle_status     ENUM('AWAITING_CONFIRMATION','IN_PROGRESS','COMPLETED','CANCELLED')
                   NOT NULL DEFAULT 'AWAITING_CONFIRMATION',
  start_date       DATE NULL,
  end_date         DATE NULL,
  created_at       DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_rc_club FOREIGN KEY (club_id) REFERENCES Club (club_id) ON DELETE CASCADE,
  CONSTRAINT fk_rc_draw FOREIGN KEY (draw_id) REFERENCES Draw (draw_id),
  CONSTRAINT fk_rc_book FOREIGN KEY (book_id) REFERENCES Books (book_id)
) ENGINE=InnoDB;

CREATE TABLE Reading_Confirmation (
  readingConf_id   INT AUTO_INCREMENT PRIMARY KEY,
  readingCycle_id  INT NOT NULL,
  clubMember_id    INT NOT NULL,
  response         ENUM('PENDING','ACCEPTED','DECLINED','ALREADY_READ') NOT NULL DEFAULT 'PENDING',
  responded_at     DATETIME NULL,
  UNIQUE KEY uq_cycle_member (readingCycle_id, clubMember_id),
  CONSTRAINT fk_rconf_cycle  FOREIGN KEY (readingCycle_id) REFERENCES Reading_Cycle (readingCycle_id) ON DELETE CASCADE,
  CONSTRAINT fk_rconf_member FOREIGN KEY (clubMember_id)   REFERENCES Club_Member (clubMember_id)     ON DELETE CASCADE
) ENGINE=InnoDB;