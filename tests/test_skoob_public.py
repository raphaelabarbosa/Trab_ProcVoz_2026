import httpx
import pytest

from backend.app.services.skoob_public import SkoobPublicProfileError, fetch_public_read_books


def test_imports_only_books_visible_in_a_public_skoob_shelf(monkeypatch):
    responses = iter([
        httpx.Response(200, text='<script>var user_id = "123";</script>', request=httpx.Request("GET", "https://www.skoob.com.br")),
        httpx.Response(200, json={"data": [{"id": 9, "titulo": "Livro público", "autor": "Autora", "paginas": 240}]}, request=httpx.Request("GET", "https://prd-api.skoob.com.br")),
    ])
    monkeypatch.setattr("backend.app.services.skoob_public.httpx.get", lambda *args, **kwargs: next(responses))

    books = fetch_public_read_books("@leitora.publica")

    assert books == [{
        "external_id": "9", "title": "Livro público", "author": "Autora", "page_count": 240,
        "isbn": None, "cover_url": None, "finished_at": None,
    }]


def test_explains_when_skoob_requires_login_to_view_a_profile(monkeypatch):
    response = httpx.Response(
        200,
        text="Você precisa fazer login no Skoob para acessar perfis de leitores",
        request=httpx.Request("GET", "https://www.skoob.com.br"),
    )
    monkeypatch.setattr("backend.app.services.skoob_public.httpx.get", lambda *args, **kwargs: response)

    with pytest.raises(SkoobPublicProfileError, match="exige login"):
        fetch_public_read_books("leitora.publica")
