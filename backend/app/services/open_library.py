from __future__ import annotations

from typing import Iterable

import httpx


SEARCH_URL = "https://openlibrary.org/search.json"
USER_AGENT = "BookClub-AcademicProject/0.1"

THEME_KEYWORDS: dict[str, tuple[str, ...]] = {
    "Fantasia": ("fantasy", "fantasia", "magic", "magia"),
    "Ficção científica": (
        "science fiction",
        "ficção científica",
        "ficcao cientifica",
        "space opera",
    ),
    "Mistério": ("mystery", "mistério", "misterio"),
    "Romance": ("romance", "love stories", "romantic"),
    "Clássicos": ("classic", "classics", "literary classics"),
    "História": ("history", "historical", "história", "historia"),
    "Biografia": ("biography", "autobiography", "memoir", "biografia"),
    "Terror": ("horror", "gothic", "terror"),
    "Aventura": ("adventure", "adventures", "aventura"),
    "Filosofia": ("philosophy", "philosophical", "filosofia"),
    "Suspense": ("suspense", "thriller", "psychological thriller"),
    "Drama": ("drama", "domestic fiction"),
    "Poesia": ("poetry", "poems", "poesia"),
    "Contos": ("short stories", "short fiction", "contos"),
    "Crônica": ("chronicles", "crônicas", "cronicas"),
    "Literatura infantil": ("children's literature", "juvenile fiction", "picture books", "literatura infantil"),
    "Literatura juvenil": ("young adult fiction", "young adult literature", "literatura juvenil"),
    "Ficção histórica": ("historical fiction", "historical novel", "ficção histórica"),
    "Distopia": ("dystopia", "dystopian", "distopia"),
    "Humor": ("humor", "humour", "comedy", "satire"),
    "Ficção policial": ("detective fiction", "police procedural", "crime fiction", "ficção policial"),
    "Literatura contemporânea": ("contemporary fiction", "literary fiction", "literatura contemporânea"),
    "Autoajuda": ("self-help", "self help", "autoajuda"),
    "Ensaios": ("essays", "ensaios"),
    "Quadrinhos": ("comics", "graphic novels", "manga", "histórias em quadrinhos"),
    "Religião": ("religion", "religious", "religião"),
    "Ciências": ("popular science", "natural sciences", "ciências"),
    "Fantasia urbana": ("urban fantasy", "fantasia urbana"),
    "Realismo mágico": ("magical realism", "realismo mágico"),
    "Literatura brasileira": ("brazilian literature", "literatura brasileira"),
}


def infer_theme_names(subjects: Iterable[str]) -> list[str]:
    normalized = [str(subject).strip().lower() for subject in subjects if str(subject).strip()]
    matches: list[str] = []
    for theme, keywords in THEME_KEYWORDS.items():
        if any(keyword in subject for subject in normalized for keyword in keywords):
            matches.append(theme)
    return matches


def _preferred_isbn(values: Iterable[str]) -> str | None:
    clean = [str(value).replace("-", "").strip() for value in values if str(value).strip()]
    return next((value for value in clean if len(value) == 13), clean[0] if clean else None)


def _preferred_portuguese_edition(doc: dict) -> dict | None:
    editions = doc.get("editions") or {}
    for edition in editions.get("docs") or []:
        languages = {str(language).strip().lower() for language in edition.get("language") or []}
        if "por" in languages:
            return edition
    return None


def normalize_search_doc(doc: dict) -> dict | None:
    key = str(doc.get("key") or "").strip()
    portuguese_edition = _preferred_portuguese_edition(doc)
    title = str((portuguese_edition or {}).get("title") or doc.get("title") or "").strip()
    authors = [str(author).strip() for author in doc.get("author_name") or [] if str(author).strip()]
    page_count = doc.get("number_of_pages_median") or (portuguese_edition or {}).get("number_of_pages")

    if not key.startswith("/works/") or not title or not authors:
        return None
    try:
        page_count = int(page_count)
    except (TypeError, ValueError):
        return None
    if page_count <= 0:
        return None

    external_id = key.rsplit("/", 1)[-1]
    edition_isbns = (portuguese_edition or {}).get("isbn") or []
    isbn = _preferred_isbn(edition_isbns) or _preferred_isbn(doc.get("isbn") or [])
    cover_id = (portuguese_edition or {}).get("cover_i") or doc.get("cover_i")
    if cover_id:
        cover_url = f"https://covers.openlibrary.org/b/id/{cover_id}-M.jpg?default=false"
    elif isbn:
        cover_url = f"https://covers.openlibrary.org/b/isbn/{isbn}-M.jpg?default=false"
    else:
        cover_url = None

    subjects = doc.get("subject") or []
    return {
        "external_id": external_id,
        "title": title,
        "author": ", ".join(authors[:3]),
        "page_count": page_count,
        "isbn": isbn,
        "cover_url": cover_url,
        "theme_names": infer_theme_names(subjects),
        "first_publish_year": doc.get("first_publish_year"),
        "source_url": f"https://openlibrary.org{key}",
    }


def search_open_library(query: str, limit: int = 18) -> list[dict]:
    requested = min(max(limit * 2, limit), 50)
    params = {
        "q": query,
        "lang": "pt",
        "limit": requested,
        "fields": (
            "key,title,author_name,isbn,cover_i,number_of_pages_median,subject,first_publish_year,"
            "editions,editions.key,editions.title,editions.language,editions.isbn,editions.cover_i,"
            "editions.number_of_pages"
        ),
    }
    with httpx.Client(timeout=8.0, headers={"User-Agent": USER_AGENT}) as client:
        response = client.get(SEARCH_URL, params=params)
        response.raise_for_status()
        payload = response.json()

    books: list[dict] = []
    seen: set[str] = set()
    for doc in payload.get("docs", []):
        book = normalize_search_doc(doc)
        if not book or book["external_id"] in seen:
            continue
        seen.add(book["external_id"])
        books.append(book)
        if len(books) >= limit:
            break
    return books
