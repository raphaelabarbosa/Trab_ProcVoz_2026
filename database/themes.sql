WITH defaults(name) AS (
    VALUES ('Fantasia'), ('Ficção científica'), ('Mistério'), ('Romance'), ('Clássicos'),
           ('História'), ('Biografia'), ('Terror'), ('Aventura'), ('Filosofia'),
           ('Suspense'), ('Drama'), ('Poesia'), ('Contos'), ('Crônica'),
           ('Literatura infantil'), ('Literatura juvenil'), ('Ficção histórica'),
           ('Distopia'), ('Humor'), ('Ficção policial'), ('Literatura contemporânea'),
           ('Autoajuda'), ('Ensaios'), ('Quadrinhos'), ('Religião'), ('Ciências'),
           ('Fantasia urbana'), ('Realismo mágico'), ('Literatura brasileira')
)
INSERT OR IGNORE INTO themes(name)
SELECT name FROM defaults WHERE name NOT IN (SELECT name FROM themes);
