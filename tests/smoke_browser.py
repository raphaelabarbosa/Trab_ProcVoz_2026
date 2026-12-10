"""Run with python -m tests.smoke_browser and Playwright installed."""

import os
import socket
import sqlite3
import threading
import time
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import httpx
import uvicorn
from playwright.sync_api import expect, sync_playwright


def open_club(browser, base_url, email, *, mobile=False):
    context = browser.new_context(
        timezone_id="America/Sao_Paulo",
        **({"viewport": {"width": 390, "height": 844}, "is_mobile": True, "has_touch": True} if mobile else {}),
    )
    page = context.new_page()
    page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base_url) else route.abort())
    page.goto(base_url)
    page.get_by_label("E-mail").fill(email)
    page.get_by_label("Senha").fill("demo1234")
    page.get_by_role("button", name="Entrar no BookClub").click()
    expect(page.locator('nav a[href="#/profile"]')).to_be_visible()
    page.evaluate("location.hash = '#/group/1'")
    expect(page.get_by_role("tab", name="Visão geral")).to_be_visible()
    return page


def check_chat(host, member, database):
    host.clock.install()
    for page in (host, member):
        page.get_by_role("tab", name="Chat", exact=True).click()
        expect(page.get_by_text("Comece a conversa")).to_be_visible()
    member.get_by_label("Sua mensagem").fill("Primeira mensagem")
    member.get_by_role("button", name="Enviar", exact=True).click()
    expect(member.get_by_role("log")).to_contain_text("Primeira mensagem")
    expect(host.get_by_role("log")).not_to_contain_text("Primeira mensagem")
    host.get_by_label("Sua mensagem").fill("Resposta do organizador")
    host.get_by_role("button", name="Enviar", exact=True).click()
    expect(host.get_by_role("log")).to_contain_text("Primeira mensagem")
    expect(host.get_by_role("log")).to_contain_text("Resposta do organizador")
    expect(member.get_by_role("log")).to_contain_text("Resposta do organizador", timeout=9000)
    with closing(sqlite3.connect(database)) as conn, conn:
        conn.executemany(
            "INSERT INTO group_messages(group_id, user_id, content) VALUES (1, 1, ?)",
            [(f"Mensagem de histórico {index}",) for index in range(101)],
        )
    host.get_by_role("tab", name="Visão geral").click()
    host.get_by_role("tab", name="Chat", exact=True).click()
    expect(host.get_by_role("log")).not_to_contain_text("Primeira mensagem")
    host.get_by_role("button", name="Carregar mensagens anteriores").click()
    expect(host.get_by_role("log")).to_contain_text("Primeira mensagem")


def check_agenda(host, member):
    for page in (host, member):
        page.get_by_role("tab", name="Calendário", exact=True).click()
        expect(page.get_by_role("heading", name="Calendário", exact=True)).to_be_visible()
    expect(member.get_by_role("button", name="Adicionar evento")).to_have_count(0)
    future = datetime.now() + timedelta(days=1)
    host.get_by_role("button", name="Adicionar evento").click()
    host.get_by_label("Título", exact=True).fill("Discussão de leitura")
    host.get_by_label("Data e hora").fill(future.strftime("%Y-%m-%dT20:30"))
    host.get_by_label("Duração em minutos").fill("90")
    host.get_by_label("Local ou link").fill("Biblioteca")
    host.get_by_label("Descrição").fill("Conversa sobre o livro do mês.")
    host.get_by_role("button", name="Criar evento").click()
    expect(host.get_by_role("heading", name="Discussão de leitura")).to_be_visible()
    expect(host.get_by_text("90 min", exact=False)).to_be_visible()

    # Os clientes estão em sessões separadas e carregam a agenda ao abrir a aba.
    member.get_by_role("tab", name="Visão geral").click()
    member.get_by_role("tab", name="Calendário", exact=True).click()
    if datetime.now().month != future.month:
        member.get_by_role("button", name="Próximo mês").click()
    member.get_by_role("button", name="20:30 Discussão de leitura").click()
    expect(member.get_by_role("heading", name="Discussão de leitura")).to_be_visible()
    expect(member.get_by_role("button", name="Editar evento", exact=True)).to_have_count(0)
    member.get_by_role("button", name="Vou (0)", exact=True).click()
    expect(member.get_by_role("button", name="Vou (1)", exact=True)).to_be_visible()
    with member.expect_download() as file:
        member.get_by_role("button", name="Baixar para meu calendário").click()
    content = Path(file.value.path()).read_text(encoding="utf-8")
    assert "SUMMARY:Discussão de leitura" in content and "DTEND:" in content
    member.evaluate("location.hash = '#/'")
    expect(member.get_by_role("heading", name="Próximos encontros")).to_be_visible()
    meeting = member.get_by_role("article").filter(has=member.get_by_role("heading", name="Discussão de leitura"))
    meeting.get_by_role("link", name="Ver na agenda").click()
    expect(member.get_by_role("heading", name="Discussão de leitura")).to_be_visible()

    host.get_by_role("button", name="Editar evento", exact=True).click()
    host.get_by_label("Local ou link").fill("Sala de leitura")
    host.get_by_role("button", name="Salvar evento").click()
    expect(host.get_by_text("Sala de leitura", exact=False)).to_be_visible()
    host.get_by_role("button", name="Cancelar evento").click()
    host.get_by_role("dialog").get_by_role("button", name="Cancelar evento").click()
    expect(host.get_by_text("Evento cancelado.", exact=True).first).to_be_visible()


def check_catalog_and_skoob(page):
    from backend.app.services.skoob import SkoobAuthError, SkoobUnavailableError
    from backend.app.services.skoob_public import SkoobPublicProfileError

    page.evaluate("location.hash = '#/profile'")
    expect(page.get_by_role("checkbox", name="Quadrinhos")).to_be_visible()
    catalog_book = {
        "external_id": "OL987654321W", "title": "Livro de teste do catálogo", "author": "Autora de teste",
        "page_count": 224, "isbn": None, "cover_url": None, "theme_names": ["Poesia"],
        "source_url": "https://openlibrary.org/works/OL987654321W",
    }
    with patch("backend.app.routers.books.search_open_library", return_value=[catalog_book]):
        page.get_by_role("combobox", name="Buscar livros por título, autor ou assunto").fill("poesia de teste")
        page.get_by_role("button", name="Buscar no Open Library").click()
        page.get_by_role("button", name="Quero ler", exact=True).click()
        wishes = page.get_by_role("region", name="Quero ler", exact=True)
        expect(wishes.get_by_role("heading", name=catalog_book["title"])).to_be_visible()
        wishes.get_by_role("button", name="Marcar como lido").click()
        expect(wishes.get_by_role("heading", name=catalog_book["title"])).to_have_count(0)
        expect(page.locator(".profile-library").get_by_role("heading", name=catalog_book["title"])).to_be_visible()

    page.get_by_label("Usuário do perfil público").fill("perfil-privado")
    with patch("backend.app.routers.users.fetch_public_read_books", side_effect=SkoobPublicProfileError("O Skoob exige login.")):
        page.get_by_role("button", name="Importar livros lidos", exact=True).click()
        expect(page.get_by_role("alert")).to_contain_text("O Skoob exige login")
    page.get_by_text("Meu perfil exige login", exact=True).click()
    page.get_by_label("Token da sessão do Skoob").fill("credencial-simulada-invalida")
    with patch("backend.app.routers.users.fetch_read_books", side_effect=SkoobAuthError("Token do Skoob inválido ou expirado.")):
        page.locator('form[data-form="import-skoob-session"] button[type="submit"]').click()
        expect(page.get_by_role("alert").filter(has_text="Token do Skoob inválido")).to_be_visible()
    with patch("backend.app.routers.users.fetch_public_read_books", side_effect=SkoobUnavailableError("O Skoob está indisponível.")):
        page.get_by_role("button", name="Importar livros lidos", exact=True).click()
        expect(page.get_by_role("alert").filter(has_text="O Skoob está indisponível.")).to_be_visible()
    imported = {
        "external_id": "923456", "title": "Livro de teste do Skoob", "author": "Autora Skoob",
        "page_count": 220, "isbn": None, "cover_url": None, "finished_at": None,
    }
    page.get_by_label("Usuário do perfil público").fill("leitora-teste")
    with patch("backend.app.routers.users.fetch_public_read_books", return_value=[imported]):
        page.get_by_role("button", name="Importar livros lidos", exact=True).click()
        expect(page.locator(".profile-library").get_by_role("heading", name=imported["title"])).to_be_visible()


def check_invite(browser, host):
    host.evaluate("location.hash = '#/clubs'")
    host.get_by_role("button", name="Novo clube").click()
    host.get_by_label("Nome do clube").fill("Clube privado de teste")
    host.get_by_label("Visibilidade").select_option("private")
    host.get_by_role("button", name="Criar clube", exact=True).click()
    host.get_by_role("tab", name="Organização").click()
    host.get_by_role("button", name="Compartilhar convite").click()
    invite = host.get_by_label("Link do clube").input_value()
    assert "/invite/" in invite
    invitee = browser.new_page()
    invitee.goto(invite)
    expect(invitee.get_by_text("Entre ou crie uma conta para usar o convite do clube.")).to_be_visible()
    invitee.get_by_label("E-mail").fill("bruno@example.com")
    invitee.get_by_label("Senha").fill("demo1234")
    invitee.get_by_role("button", name="Entrar no BookClub").click()
    expect(invitee.get_by_label("Código de convite")).to_have_value(invite.rsplit("/", 1)[1])
    invitee.get_by_role("button", name="Entrar no clube").click()
    expect(invitee.get_by_role("heading", name="Clube privado de teste")).to_be_visible()
    expect(invitee.get_by_role("tab", name="Organização")).to_have_count(0)
    assert "/invite/" not in invitee.url
    invitee.context.close()


def main():
    with TemporaryDirectory(prefix="bookclub-browser-") as folder, socket.socket() as listener:
        os.environ["BOOKCLUB_DB_PATH"] = str(Path(folder) / "browser.db")
        os.environ["BOOKCLUB_SEED_DEMO"] = "1"
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
        base_url = f"http://127.0.0.1:{port}"
        server = uvicorn.Server(uvicorn.Config("backend.app.main:app", log_level="warning", ws="none"))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
        thread.start()
        deadline = time.monotonic() + 10
        while not server.started and thread.is_alive() and time.monotonic() < deadline:
            time.sleep(0.05)
        try:
            assert httpx.get(f"{base_url}/api/health", timeout=2).json() == {"status": "ok"}
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(channel=os.getenv("BOOKCLUB_BROWSER_CHANNEL", "chrome"))
                host = open_club(browser, base_url, "ana@example.com")
                member = open_club(browser, base_url, "bruno@example.com", mobile=True)
                check_chat(host, member, os.environ["BOOKCLUB_DB_PATH"])
                print("Chat em duas sessões verificado.")
                check_agenda(host, member)
                print("Agenda, presença e exportação verificadas em desktop e celular.")
                check_catalog_and_skoob(host)
                print("Gêneros, fluxo do Open Library e falhas simuladas do Skoob verificados.")
                check_invite(browser, host)
                print("Convite para clube privado verificado a partir de uma sessão sem login.")
                browser.close()
        finally:
            server.should_exit = True
            thread.join(5)


if __name__ == "__main__":
    main()
