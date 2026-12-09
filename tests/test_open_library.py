from backend.app.services.open_library import infer_theme_names, normalize_search_doc


def test_prefers_portuguese_edition_title_isbn_and_cover():
    doc = {
        "key": "/works/OL1W",
        "title": "Pride and Prejudice",
        "author_name": ["Jane Austen"],
        "number_of_pages_median": 432,
        "isbn": ["1111111111"],
        "cover_i": 10,
        "editions": {
            "docs": [
                {
                    "key": "/books/OL1M",
                    "title": "Orgulho e Preconceito",
                    "language": ["por"],
                    "isbn": ["9780000000001"],
                    "cover_i": 99,
                }
            ]
        },
    }

    book = normalize_search_doc(doc)

    assert book["title"] == "Orgulho e Preconceito"
    assert book["isbn"] == "9780000000001"
    assert "/b/id/99-M.jpg" in book["cover_url"]


def test_uses_work_title_when_no_portuguese_edition_exists():
    doc = {
        "key": "/works/OL2W",
        "title": "The Hobbit",
        "author_name": ["J. R. R. Tolkien"],
        "number_of_pages_median": 310,
        "editions": {
            "docs": [
                {"key": "/books/OL2M", "title": "The Hobbit", "language": ["eng"]}
            ]
        },
    }

    book = normalize_search_doc(doc)

    assert book["title"] == "The Hobbit"


def test_normalizes_open_library_result():
    result = normalize_search_doc(
        {
            "key": "/works/OL123W",
            "title": "Livro de teste",
            "author_name": ["Autora Teste"],
            "number_of_pages_median": 320,
            "isbn": ["1234567890", "9781234567897"],
            "cover_i": 12345,
            "subject": ["Fantasy", "Adventure stories"],
            "first_publish_year": 2001,
        }
    )

    assert result is not None
    assert result["external_id"] == "OL123W"
    assert result["isbn"] == "9781234567897"
    assert result["page_count"] == 320
    assert result["theme_names"] == ["Fantasia", "Aventura"]
    assert "/b/id/12345-M.jpg" in result["cover_url"]


def test_ignores_results_without_page_count():
    result = normalize_search_doc(
        {"key": "/works/OL1W", "title": "Sem páginas", "author_name": ["Autor"]}
    )
    assert result is None


def test_maps_subjects_to_existing_themes():
    themes = infer_theme_names(["Science fiction", "Dystopian fiction", "Philosophy"])
    assert themes == ["Ficção científica", "Filosofia", "Distopia"]


def test_uses_portuguese_edition_page_count_when_work_has_none():
    result = normalize_search_doc({
        "key": "/works/OL3W", "title": "Livro", "author_name": ["Autora"],
        "editions": {"docs": [{"language": ["por"], "number_of_pages": 245}]},
    })
    assert result["page_count"] == 245
