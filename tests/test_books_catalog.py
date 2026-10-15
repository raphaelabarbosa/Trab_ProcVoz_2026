from backend.app.routers.books import list_books
from tests.test_selection import db


def test_catalog_lists_every_book_in_the_database_including_seeded_ones():
    conn = db()
    conn.execute("INSERT INTO books(title,author,page_count,external_source,external_id) VALUES ('Antigo','A',10,'seed','s1')")
    conn.execute("INSERT INTO books(title,author,page_count,external_source,external_id) VALUES ('Importado','B',20,'openlibrary','OL1W')")
    conn.execute("INSERT INTO books(title,author,page_count) VALUES ('Manual','C',30)")

    titles = [book["title"] for book in list_books(search="", theme_id=None, limit=80, conn=conn)]

    assert titles == ["Antigo", "Importado", "Manual"]
    conn.close()
