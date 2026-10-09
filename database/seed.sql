INSERT OR IGNORE INTO themes(name) VALUES
('Fantasia'), ('Ficção científica'), ('Mistério'), ('Romance'), ('Clássicos'),
('História'), ('Biografia'), ('Terror'), ('Aventura'), ('Filosofia');

INSERT OR IGNORE INTO books(title, author, page_count, isbn, external_source, external_id) VALUES
('1984', 'George Orwell', 328, '9780451524935', 'seed', '1984'),
('Duna', 'Frank Herbert', 688, '9780441172719', 'seed', 'dune'),
('O Hobbit', 'J. R. R. Tolkien', 310, '9780547928227', 'seed', 'hobbit'),
('Orgulho e Preconceito', 'Jane Austen', 432, '9780141439518', 'seed', 'pride'),
('O Nome da Rosa', 'Umberto Eco', 536, '9780156001311', 'seed', 'rose'),
('Frankenstein', 'Mary Shelley', 280, '9780141439471', 'seed', 'frankenstein'),
('Sapiens', 'Yuval Noah Harari', 464, '9780062316097', 'seed', 'sapiens'),
('O Conto da Aia', 'Margaret Atwood', 320, '9780385490818', 'seed', 'handmaid'),
('A Metamorfose', 'Franz Kafka', 128, '9780553213690', 'seed', 'metamorphosis'),
('Fundação', 'Isaac Asimov', 296, '9780553293357', 'seed', 'foundation'),
('Assassinato no Expresso do Oriente', 'Agatha Christie', 256, '9780062693662', 'seed', 'orient'),
('O Estrangeiro', 'Albert Camus', 160, '9780679720201', 'seed', 'stranger');

-- O Open Library Covers permite obter capas publicas diretamente pelo ISBN,
-- sem chave de API. O UPDATE tambem preenche bancos ja existentes sem apagar
-- usuarios, grupos ou progresso.
UPDATE books
SET cover_url = 'https://covers.openlibrary.org/b/isbn/' || isbn || '-M.jpg'
WHERE isbn IS NOT NULL
  AND TRIM(isbn) <> ''
  AND (cover_url IS NULL OR TRIM(cover_url) = '');

INSERT OR IGNORE INTO book_themes(book_id, theme_id)
SELECT b.id, t.id FROM books b, themes t WHERE
(b.external_id = '1984' AND t.name IN ('Ficção científica', 'Clássicos')) OR
(b.external_id = 'dune' AND t.name IN ('Ficção científica', 'Aventura')) OR
(b.external_id = 'hobbit' AND t.name IN ('Fantasia', 'Aventura')) OR
(b.external_id = 'pride' AND t.name IN ('Romance', 'Clássicos')) OR
(b.external_id = 'rose' AND t.name IN ('Mistério', 'História')) OR
(b.external_id = 'frankenstein' AND t.name IN ('Terror', 'Clássicos')) OR
(b.external_id = 'sapiens' AND t.name IN ('História')) OR
(b.external_id = 'handmaid' AND t.name IN ('Ficção científica')) OR
(b.external_id = 'metamorphosis' AND t.name IN ('Clássicos', 'Filosofia')) OR
(b.external_id = 'foundation' AND t.name IN ('Ficção científica')) OR
(b.external_id = 'orient' AND t.name IN ('Mistério')) OR
(b.external_id = 'stranger' AND t.name IN ('Clássicos', 'Filosofia'));

