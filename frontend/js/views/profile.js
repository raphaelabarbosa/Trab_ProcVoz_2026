import { bookCover, escapeHtml } from "../ui.js?v=20261015.6";

export function profileView({ user, themes, readBooks, filterThemeId = "", externalBooks = [], externalQuery = "" }) {
  const selectedThemes = new Set(user.themes.map((theme) => theme.id));
  return `
    <div class="topbar">
      <div><div class="eyebrow">Sua conta</div><h2>Perfil de leitura</h2><p class="muted">Preferências e histórico alimentam o cálculo dos clubes em que você participa.</p></div>
    </div>
    <section class="card">
        <div class="eyebrow">Preferências</div><h3>Dados e temas favoritos</h3>
        <form class="form" data-form="profile">
          <div class="field"><label>Nome</label><input class="input" name="name" required minlength="2" value="${escapeHtml(user.name)}" /></div>
          <div class="field"><label>E-mail</label><input class="input" value="${escapeHtml(user.email)}" disabled /></div>
          <div class="field"><label>Temas que você gosta</label><div class="check-grid">${themes.map((theme) => `<label class="check-chip"><input type="checkbox" name="theme_ids" value="${theme.id}" ${selectedThemes.has(theme.id) ? "checked" : ""}/><span>${escapeHtml(theme.name)}</span></label>`).join("")}</div></div>
          <button class="btn btn-primary" type="submit">Salvar perfil</button>
        </form>
    </section>
    <section class="section external-catalog">
      <div class="section-head">
        <div><div class="eyebrow">Open Library</div><h2>Explorar livros</h2><p class="muted small">Pesquise por título, autor ou assunto para consultar livros e adicioná-los ao seu histórico de lidos.</p></div>
      </div>
      <form class="catalog-search" data-form="external-search">
        <div class="catalog-search-field">
          <input class="input" name="q" minlength="2" maxlength="120" required autocomplete="off" value="${escapeHtml(externalQuery)}" placeholder="Ex.: Machado de Assis, Tolkien, ficção científica…" data-external-search-input aria-autocomplete="list" aria-expanded="false" aria-controls="book-autocomplete" />
          <div class="book-autocomplete" id="book-autocomplete" data-book-autocomplete role="listbox" hidden></div>
        </div>
        <button class="btn btn-secondary" type="submit">Buscar no Open Library</button>
      </form>
      ${externalBooks.length ? `<div class="external-results">${externalBooks.map((book, index) => `
        <article class="catalog-book card external-book">
          ${bookCover(book, false, true)}
          <div class="catalog-book-info">
            <h3>${escapeHtml(book.title)}</h3>
            <p class="muted small">${escapeHtml(book.author)} • ${book.page_count} páginas${book.first_publish_year ? ` • ${escapeHtml(book.first_publish_year)}` : ""}</p>
            ${book.theme_names?.length ? `<div class="badges">${book.theme_names.slice(0, 3).map((theme) => `<span class="badge">${escapeHtml(theme)}</span>`).join("")}</div>` : ""}
            <div class="card-actions"><button class="btn ${book.already_read ? "btn-ghost" : "btn-primary"}" data-import-book="${index}" ${book.already_read ? "disabled" : ""}>${book.already_read ? "Já nos lidos" : "Adicionar aos lidos"}</button><a class="source-link small" href="${escapeHtml(book.source_url)}" target="_blank" rel="noreferrer">Ver no Open Library ↗</a></div>
          </div>
        </article>`).join("")}</div>` : externalQuery ? `<div class="empty">Nenhuma opção encontrada para “${escapeHtml(externalQuery)}”.</div>` : ""}
    </section>
    <section class="section">
      <div class="section-head">
        <div><div class="eyebrow">Histórico</div><h2>Livros lidos</h2></div>
        <select class="select" data-read-filter style="max-width:240px"><option value="">Todos os temas</option>${themes.map((theme) => `<option value="${theme.id}" ${String(theme.id) === String(filterThemeId) ? "selected" : ""}>${escapeHtml(theme.name)}</option>`).join("")}</select>
      </div>
      ${readBooks.length ? `<div class="grid">${readBooks.map((book) => `<article class="card history-book-card">${bookCover(book, false, true)}<div><div class="badges">${book.themes.map((name) => `<span class="badge">${escapeHtml(name)}</span>`).join("")}</div><h3>${escapeHtml(book.title)}</h3><p class="muted small">${escapeHtml(book.author)} • ${book.page_count} páginas</p><button class="link-button" data-remove-read-book="${book.id}">Remover do histórico</button></div></article>`).join("")}</div>` : `<div class="empty">Nenhum livro encontrado para este filtro.</div>`}
    </section>`;
}
