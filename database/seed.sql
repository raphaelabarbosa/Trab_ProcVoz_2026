INSERT OR IGNORE INTO themes(name) VALUES
('Fantasia'), ('Ficção científica'), ('Mistério'), ('Romance'), ('Clássicos'),
('História'), ('Biografia'), ('Terror'), ('Aventura'), ('Filosofia'),
('Suspense'), ('Drama'), ('Poesia'), ('Contos'), ('Crônica'),
('Literatura infantil'), ('Literatura juvenil'), ('Ficção histórica'),
('Distopia'), ('Humor'), ('Ficção policial'), ('Literatura contemporânea'),
('Autoajuda'), ('Ensaios'), ('Quadrinhos'), ('Religião'), ('Ciências'),
('Fantasia urbana'), ('Realismo mágico'), ('Literatura brasileira');

-- O Open Library Covers permite obter capas publicas diretamente pelo ISBN,
-- sem chave de API. O UPDATE tambem preenche bancos ja existentes sem apagar
-- usuarios, grupos ou progresso.
UPDATE books
SET cover_url = 'https://covers.openlibrary.org/b/isbn/' || isbn || '-M.jpg'
WHERE isbn IS NOT NULL
  AND TRIM(isbn) <> ''
  AND (cover_url IS NULL OR TRIM(cover_url) = '');

