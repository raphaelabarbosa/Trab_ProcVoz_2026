import { bookCover, escapeHtml } from "../ui.js?v=20261111.1";
import { wishlistButton } from "./wishlist.js";

export function bookDetailModal(book, alreadyRead = false, wished = false) {
  return `<div class="catalog-detail">
    <div class="modal-head"><div><div class="eyebrow">Biblioteca do BookClub</div><h2>Sobre este livro</h2></div><button class="icon-button" type="button" data-action="close-modal" aria-label="Fechar">×</button></div>
    <div class="book-card">${bookCover(book)}<div>
      <h3>${escapeHtml(book.title)}</h3>
      <p class="muted">${escapeHtml(book.author)}${book.page_count ? ` · ${book.page_count} páginas` : ""}</p>
      <div class="badges">${(book.themes || []).map((theme) => `<span class="badge">${escapeHtml(theme)}</span>`).join("")}</div>
    </div></div>
    <p class="muted small">Os livros da biblioteca podem ser escolhidos pelos clubes de acordo com suas regras de seleção.</p>
    <div class="card-actions"><button class="btn btn-primary" type="button" data-add-read-book="${book.id}" ${alreadyRead ? "disabled" : ""}>${alreadyRead ? "Já está no seu histórico" : "Marcar como lido"}</button>${alreadyRead ? "" : wishlistButton(book.id, wished)}<button class="btn btn-ghost" type="button" data-action="close-modal">Voltar</button></div>
  </div>`;
}

export function exploreView({ books, themes, readBooks, wishBooks = [], query = "", themeId = "", externalBooks = [], externalQuery = "" }) {
  const readIds = new Set(readBooks.map((item) => item.id));
  const wishIds = new Set(wishBooks.map((item) => item.id));
  return `<div class="page-enter">
    <header class="catalog-page-hero">
      <div><div class="eyebrow">Entre páginas e possibilidades</div><h1>O próximo favorito <em>está por aqui.</em></h1>
      <p class="muted">Pesquise nosso acervo e descubra novos títulos para a sua estante.</p></div>
      <div class="catalog-ornament" aria-hidden="true"><span>BOOKS</span><span>FOR</span><span>EVERYONE ↗</span></div>
    </header>
    <section class="catalog-local">
      <div class="section-head"><div><div class="eyebrow">Acervo selecionado</div><h2>Explore a biblioteca</h2></div><span class="section-count">${books.length} ${books.length === 1 ? "título" : "títulos"}</span></div>
      <form class="catalog-filters" data-form="catalog-search">
        <div class="field"><label for="catalog-query">Título ou autor</label><input class="input" id="catalog-query" name="search" value="${escapeHtml(query)}" placeholder="O que você quer ler?" /></div>
        <div class="field"><label for="catalog-theme">Tema</label><select class="select" id="catalog-theme" name="theme_id" data-catalog-theme><option value="">Todos os temas</option>${themes.map((theme) => `<option value="${theme.id}" ${String(theme.id) === String(themeId) ? "selected" : ""}>${escapeHtml(theme.name)}</option>`).join("")}</select></div>
        <button class="btn btn-primary" type="submit">Buscar <span aria-hidden="true">→</span></button>
      </form>
      ${books.length ? `<div class="grid book-catalog">${books.map((book) => `<article class="card catalog-book">
        ${bookCover(book, false, true)}
        <div class="catalog-book-info"><div class="eyebrow">${escapeHtml(book.themes?.[0] || "Literatura")}</div><h3>${escapeHtml(book.title)}</h3><p class="small muted">${escapeHtml(book.author)}</p><p class="small muted">${book.page_count ? `${book.page_count} páginas` : "Páginas não informadas"}</p>
        <div class="card-actions"><button type="button" class="btn btn-ghost btn-compact" data-book-detail="${book.id}">Ver detalhes</button>${readIds.has(book.id) ? "" : wishlistButton(book.id, wishIds.has(book.id))}<button type="button" class="link-button" data-add-read-book="${book.id}" ${readIds.has(book.id) ? "disabled" : ""}>${readIds.has(book.id) ? "✓ Já lido" : "+ Já li"}</button></div></div>
      </article>`).join("")}</div>` : `<div class="empty"><h3>Nenhum livro encontrado</h3><p>Experimente outra busca ou selecione um tema diferente.</p></div>`}
    </section>
    <section class="section external-catalog">
      <div class="section-head"><div><div class="eyebrow">O mundo dos livros</div><h2>Explore além da estante</h2><p class="muted small">Busque no Open Library e salve livros para ler ou adicionar ao histórico.</p></div></div>
      <form class="catalog-search" data-form="external-search"><div class="catalog-search-field">
        <input class="input" name="q" minlength="2" maxlength="120" required autocomplete="off" value="${escapeHtml(externalQuery)}" placeholder="Ex.: Clarice Lispector, fantasia, contos…" aria-label="Buscar por título, autor ou assunto no Open Library" data-external-search-input role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="book-autocomplete" />
        <div class="book-autocomplete" id="book-autocomplete" data-book-autocomplete role="listbox" hidden></div></div>
        <button class="btn btn-secondary" type="submit">Buscar livros</button></form>
      ${externalBooks.length ? `<div class="external-results">${externalBooks.map((book, index) => `<article class="catalog-book card external-book">
        ${bookCover(book, false, true)}<div class="catalog-book-info"><h3>${escapeHtml(book.title)}</h3>
        <p class="muted small">${escapeHtml(book.author)} · ${book.page_count} páginas${book.first_publish_year ? ` · ${escapeHtml(book.first_publish_year)}` : ""}</p>
        <div class="badges">${(book.theme_names || []).slice(0, 3).map((name) => `<span class="badge">${escapeHtml(name)}</span>`).join("")}</div>
        <div class="card-actions"><button class="btn ${book.already_read ? "btn-ghost" : "btn-primary"}" data-import-book="${index}" ${book.already_read ? "disabled" : ""}>${book.already_read ? "✓ Já lido" : "Adicionar aos lidos"}</button>${book.already_read ? "" : wishlistButton(index, wishIds.has(book.local_book_id), true)}${String(book.source_url || "").startsWith("https://openlibrary.org/") ? `<a class="source-link small" href="${escapeHtml(book.source_url)}" target="_blank" rel="noopener noreferrer">Ver na fonte ↗</a>` : ""}</div>
        </div></article>`).join("")}</div>` : externalQuery ? `<div class="empty">Nenhum resultado para “${escapeHtml(externalQuery)}”.</div>` : ""}
    </section>
  </div>`;
}
