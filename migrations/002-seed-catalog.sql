USE book_club;

INSERT IGNORE INTO Genres (genres_name) VALUES
('Fantasia'), ('Ficção científica'), ('Mistério'), ('Romance'), ('Clássicos'),
('História'), ('Biografia'), ('Terror'), ('Aventura'), ('Filosofia');

INSERT IGNORE INTO Books
  (book_name, publi_id, page_count, isbn, external_source, external_id)
VALUES
('1984', NULL, 328, '9780451524935', 'seed', '1984'),
('Duna', NULL, 688, '9780441172719', 'seed', 'dune'),
('O Hobbit', NULL, 310, '9780547928227', 'seed', 'hobbit'),
('Orgulho e Preconceito', NULL, 432, '9780141439518', 'seed', 'pride'),
('O Nome da Rosa', NULL, 536, '9780156001311', 'seed', 'rose'),
('Frankenstein', NULL, 280, '9780141439471', 'seed', 'frankenstein'),
('Sapiens', NULL, 464, '9780062316097', 'seed', 'sapiens'),
('O Conto da Aia', NULL, 320, '9780385490818', 'seed', 'handmaid'),
('A Metamorfose', NULL, 128, '9780553213690', 'seed', 'metamorphosis'),
('Fundação', NULL, 296, '9780553293357', 'seed', 'foundation'),
('Assassinato no Expresso do Oriente', NULL, 256, '9780062693662', 'seed', 'orient'),
('O Estrangeiro', NULL, 160, '9780679720201', 'seed', 'stranger');

UPDATE Books
SET cover_url = CONCAT('https://covers.openlibrary.org/b/isbn/', isbn, '-M.jpg')
WHERE isbn IS NOT NULL AND TRIM(isbn) <> ''
  AND (cover_url IS NULL OR TRIM(cover_url) = '');

INSERT IGNORE INTO Author (author_name) VALUES
('George Orwell'), ('Frank Herbert'), ('J. R. R. Tolkien'), ('Jane Austen'),
('Umberto Eco'), ('Mary Shelley'), ('Yuval Noah Harari'), ('Margaret Atwood'),
('Franz Kafka'), ('Isaac Asimov'), ('Agatha Christie'), ('Albert Camus');

INSERT IGNORE INTO Book_Authors (book_id, author_id)
SELECT b.book_id, a.author_id
FROM Books b
JOIN Author a ON a.author_name = CASE b.external_id
  WHEN '1984' THEN 'George Orwell'
  WHEN 'dune' THEN 'Frank Herbert'
  WHEN 'hobbit' THEN 'J. R. R. Tolkien'
  WHEN 'pride' THEN 'Jane Austen'
  WHEN 'rose' THEN 'Umberto Eco'
  WHEN 'frankenstein' THEN 'Mary Shelley'
  WHEN 'sapiens' THEN 'Yuval Noah Harari'
  WHEN 'handmaid' THEN 'Margaret Atwood'
  WHEN 'metamorphosis' THEN 'Franz Kafka'
  WHEN 'foundation' THEN 'Isaac Asimov'
  WHEN 'orient' THEN 'Agatha Christie'
  WHEN 'stranger' THEN 'Albert Camus'
END
WHERE b.external_source = 'seed';

INSERT IGNORE INTO Book_Genres (book_id, genres_id)
SELECT b.book_id, g.genres_id
FROM Books b
JOIN Genres g ON
  (b.external_id = '1984' AND g.genres_name IN ('Ficção científica', 'Clássicos')) OR
  (b.external_id = 'dune' AND g.genres_name IN ('Ficção científica', 'Aventura')) OR
  (b.external_id = 'hobbit' AND g.genres_name IN ('Fantasia', 'Aventura')) OR
  (b.external_id = 'pride' AND g.genres_name IN ('Romance', 'Clássicos')) OR
  (b.external_id = 'rose' AND g.genres_name IN ('Mistério', 'História')) OR
  (b.external_id = 'frankenstein' AND g.genres_name IN ('Terror', 'Clássicos')) OR
  (b.external_id = 'sapiens' AND g.genres_name = 'História') OR
  (b.external_id = 'handmaid' AND g.genres_name = 'Ficção científica') OR
  (b.external_id = 'metamorphosis' AND g.genres_name IN ('Clássicos', 'Filosofia')) OR
  (b.external_id = 'foundation' AND g.genres_name = 'Ficção científica') OR
  (b.external_id = 'orient' AND g.genres_name = 'Mistério') OR
  (b.external_id = 'stranger' AND g.genres_name IN ('Clássicos', 'Filosofia'))
WHERE b.external_source = 'seed';
