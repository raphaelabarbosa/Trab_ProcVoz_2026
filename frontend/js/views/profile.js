import { bookCover, escapeHtml, initials } from "../ui.js?v=20261029.1";

export function profileView({ user, themes, readBooks, filterThemeId = "", externalBooks = [], externalQuery = "" }) {
  const selectedThemes = new Set(user.themes.map((theme) => theme.id));
  return `<div class="page-enter">
    <section class="profile-summary"><span class="avatar">${escapeHtml(initials(user.name))}</span><div><div class="eyebrow">Sua estante</div><h2>${escapeHtml(user.name)}</h2><p class="muted small">Preferências e leituras ajudam seu clube a descobrir o próximo livro.</p></div><div class="profile-stats"><span><strong>${readBooks.length}</strong>lidos</span><span><strong>${user.themes.length}</strong>temas</span></div></section>
    <div class="profile-grid"><section class="card profile-form-card">
        <div class="eyebrow">Preferências</div><h3>Dados e temas favoritos</h3>
        <form class="form" data-form="profile">
          <div class="field"><label>Nome</label><input class="input" name="name" required minlength="2" value="${escapeHtml(user.name)}" /></div>
          <div class="field"><label>E-mail</label><input class="input" value="${escapeHtml(user.email)}" disabled /></div>
          <div class="field"><label>Temas que você gosta</label><div class="check-grid">${themes.map((theme) => `<label class="check-chip"><input type="checkbox" name="theme_ids" value="${theme.id}" ${selectedThemes.has(theme.id) ? "checked" : ""}/><span>${escapeHtml(theme.name)}</span></label>`).join("")}</div></div>
          <button class="btn btn-primary" type="submit">Salvar perfil</button>
        </form>
    </section><section class="external-catalog card"><div class="section-head"><div><div class="eyebrow">Descobrir</div><h2>Explorar livros</h2><p class="muted small">Faça uma busca rápida ou abra o catálogo completo.</p></div><button class="btn btn-ghost btn-compact" data-nav="#/explore">Abrir catálogo</button></div><form class="catalog-search" data-form="external-search"><div class="catalog-search-field"><input class="input" name="q" minlength="2" maxlength="120" required autocomplete="off" value="${escapeHtml(externalQuery)}" placeholder="Título, autor ou assunto…" data-external-search-input aria-autocomplete="list" aria-expanded="false" aria-controls="book-autocomplete" /><div class="book-autocomplete" id="book-autocomplete" data-book-autocomplete role="listbox" hidden></div></div><button class="btn btn-secondary" type="submit">Buscar no Open Library</button></form>${externalBooks.length ? `<div class="external-results">${externalBooks.map((book, index) => `<article class="catalog-book card external-book">${bookCover(book, false, true)}<div class="catalog-book-info"><h3>${escapeHtml(book.title)}</h3><p class="muted small">${escapeHtml(book.author)} · ${book.page_count} páginas</p><div class="card-actions"><button class="btn ${book.already_read ? "btn-ghost" : "btn-primary"}" data-import-book="${index}" ${book.already_read ? "disabled" : ""}>${book.already_read ? "✓ Já lido" : "Adicionar aos lidos"}</button></div></div></article>`).join("")}</div>` : ""}</section><section class="profile-library">
      <div class="section-head">
        <div><div class="eyebrow">Histórico</div><h2>Sua biblioteca</h2><p class="muted small">Uma memória das histórias que já fizeram parte da sua jornada.</p></div>
        <select class="select" data-read-filter style="max-width:240px"><option value="">Todos os temas</option>${themes.map((theme) => `<option value="${theme.id}" ${String(theme.id) === String(filterThemeId) ? "selected" : ""}>${escapeHtml(theme.name)}</option>`).join("")}</select>
      </div>
      ${readBooks.length ? `<div class="grid reading-timeline">${readBooks.map((book) => `<article class="card history-book-card">${bookCover(book, false, true)}<div><div class="badges">${book.themes.map((name) => `<span class="badge">${escapeHtml(name)}</span>`).join("")}</div><h3>${escapeHtml(book.title)}</h3><p class="muted small">${escapeHtml(book.author)} · ${book.page_count} páginas</p><button class="link-button" data-remove-read-book="${book.id}">Remover do histórico</button></div></article>`).join("")}</div>` : `<div class="empty"><h3>Sua estante ainda está vazia</h3><p>Explore o catálogo e marque os livros que você já leu.</p><button class="btn btn-primary" data-nav="#/explore">Explorar livros</button></div>`}
    </section></div></div>`;
}
