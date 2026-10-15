import pytest


@pytest.fixture(autouse=True)
def offline_open_library(monkeypatch):
    """Evita chamadas reais ao Open Library: os testes usam apenas dados locais."""
    monkeypatch.setattr("backend.app.services.selection.search_open_library", lambda *_args, **_kwargs: [])
