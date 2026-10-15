import base64
import json
import sqlite3
from pathlib import Path

from backend.app.routers import users as users_router
from backend.app.schemas import SkoobImportInput
from backend.app.services import skoob as skoob_service
from backend.app.services.skoob import _normalize_read_book, _user_id_from_token


ROOT = Path(__file__).resolve().parents[1]


def _token(payload: dict) -> str:
    encoded = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    return f"header.{encoded}.signature"


def _memory_db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript((ROOT / "database" / "schema.sql").read_text(encoding="utf-8"))
    conn.execute(
        "INSERT INTO users(name, email, password_hash, password_salt) VALUES (?, ?, ?, ?)",
        ("Leitora", "leitora@example.com", "hash", "salt"),
    )
    conn.commit()
    return conn


def test_reads_user_id_from_skoob_token():
    assert _user_id_from_token(_token({"id": "67bd1a2270c4abc337d09e17"})) == "67bd1a2270c4abc337d09e17"


def test_normalizes_skoob_read_book():
    book = _normalize_read_book(
        {
            "edicao_id": "987",
            "ranking": 5,
            "edicao": {
                "titulo": "Livro de teste",
                "autor": "Autora Teste",
                "isbn": "9781234567897",
                "paginas": 321,
            },
        }
    )

    assert book["external_id"] == "987"
    assert book["title"] == "Livro de teste"
    assert book["author"] == "Autora Teste"
    assert book["isbn"] == "9781234567897"
    assert book["page_count"] == 321
    assert "9781234567897" in book["cover_url"]


def test_skoob_import_is_idempotent(monkeypatch):
    imported = [
        {
            "external_id": "99",
            "title": "Novo Livro",
            "author": "Pessoa Autora",
            "page_count": 250,
            "isbn": "9780000000099",
            "cover_url": "https://example.test/99.jpg",
            "finished_at": None,
        }
    ]
    monkeypatch.setattr(users_router, "fetch_read_books", lambda _token: imported)
    conn = _memory_db()
    try:
        user = conn.execute("SELECT * FROM users WHERE email='leitora@example.com'").fetchone()
        payload = SkoobImportInput(token=_token({"id": "user-test"}))

        first = users_router.import_skoob_read_books(payload, user=user, conn=conn)
        second = users_router.import_skoob_read_books(payload, user=user, conn=conn)

        assert first["created_books"] == 1
        assert first["marked_read"] == 1
        assert second["created_books"] == 0
        assert second["marked_read"] == 0
        assert second["already_read"] == 1
        assert conn.execute("SELECT COUNT(*) FROM books WHERE external_source='skoob'").fetchone()[0] == 1
        assert conn.execute("SELECT COUNT(*) FROM user_read_books").fetchone()[0] == 1
    finally:
        conn.close()


def test_preserves_skoob_authorization_header(monkeypatch):
    token = _token({"id": "user-test"})
    authorization = f"Bearer {token}"
    captured = {}

    class Response:
        status_code = 200

        def raise_for_status(self):
            return None

        def json(self):
            return []

    def fake_get(_url, *, params, headers, timeout):
        captured["authorization"] = headers["Authorization"]
        return Response()

    monkeypatch.setattr(skoob_service.httpx, "get", fake_get)
    assert skoob_service.fetch_read_books(authorization) == []
    assert captured["authorization"] == authorization
