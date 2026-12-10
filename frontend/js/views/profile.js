import { bookCover, escapeHtml, initials } from "../ui.js?v=20261111.1";
import { wishlistButton, wishlistView } from "./wishlist.js";

function searchLibrary(externalBooks, externalQuery, wishBooks) {
  const wishIds = new Set(wishBooks.map((book) => book.id));
  return `<section class="external-catalog card">
    <div class="section-head"><div><div class="eyebrow">Descobrir</div><h2>Explorar livros</h2><p class="muted small">Faça uma busca rápida ou abra o catálogo completo.</p></div><button class="btn btn-ghost btn-compact" data-nav="#/explore">Abrir catálogo</button></div>
    <form class="catalog-search" data-form="external-search">
      <div class="catalog-search-field">
        <input class="input" name="q" minlength="2" maxlength="120" required autocomplete="off" value="${escapeHtml(externalQuery)}" placeholder="Título, autor ou assunto…" aria-label="Buscar livros por título, autor ou assunto" data-external-search-input role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="book-autocomplete" />
        <div class="book-autocomplete" id="book-autocomplete" data-book-autocomplete role="listbox" hidden></div>
      </div>
      <button class="btn btn-secondary" type="submit">Buscar no Open Library</button>
    </form>
    ${externalBooks.length ? `<div class="external-results">${externalBooks.map((book, index) => `<article class="catalog-book card external-book">
      ${bookCover(book, false, true)}
      <div class="catalog-book-info"><h3>${escapeHtml(book.title)}</h3><p class="muted small">${escapeHtml(book.author)} · ${book.page_count} páginas</p>
        <div class="card-actions">
          <button class="btn ${book.already_read ? "btn-ghost" : "btn-primary"}" data-import-book="${index}" ${book.already_read ? "disabled" : ""}>${book.already_read ? "✓ Já lido" : "Adicionar aos lidos"}</button>
          ${book.already_read ? "" : wishlistButton(index, wishIds.has(book.local_book_id), true)}
          ${String(book.source_url || "").startsWith("https://openlibrary.org/") ? `<a href="${escapeHtml(book.source_url)}" class="source-link small" target="_blank" rel="noopener noreferrer">Ver na fonte ↗</a>` : ""}
        </div>
      </div>
    </article>`).join("")}</div>` : ""}
  </section>`;
}

export function profileView({ user, themes, readBooks, wishBooks = [], reviews = [], filterThemeId = "", externalBooks = [], externalQuery = "", readBookCount = readBooks.length }) {
  const selectedThemes = new Set(user.themes.map((theme) => theme.id));
  return `<div class="page-enter">
    <section class="profile-summary"><span class="avatar">${escapeHtml(initials(user.name))}</span><div><div class="eyebrow">Meu espaço</div><h2>${escapeHtml(user.name)}</h2><p class="muted small">Sua história como leitor, capítulo por capítulo.</p></div><div class="profile-stats"><span><strong>${readBookCount}</strong>livros lidos</span><span><strong>${user.themes.length}</strong>temas favoritos</span></div></section>
    <div class="profile-grid"><section class="card profile-form-card">
        <div class="eyebrow">Preferências</div><h3>Dados e temas favoritos</h3>
        <form class="form" data-form="profile">
          <div class="field"><label for="profile-name">Nome</label><input class="input" id="profile-name" name="name" required minlength="2" value="${escapeHtml(user.name)}" /></div>
          <div class="field"><label for="profile-email">E-mail</label><input class="input" id="profile-email" type="email" value="${escapeHtml(user.email)}" disabled /></div>
          <div class="field" role="group" aria-labelledby="profile-themes-label"><span class="field-label" id="profile-themes-label">Temas que você gosta</span><div class="check-grid">${themes.map((theme) => `<label class="check-chip"><input type="checkbox" name="theme_ids" value="${theme.id}" ${selectedThemes.has(theme.id) ? "checked" : ""}/><span>${escapeHtml(theme.name)}</span></label>`).join("")}</div></div>
          <button class="btn btn-primary" type="submit">Salvar perfil</button>
        </form>
    </section>${searchLibrary(externalBooks, externalQuery, wishBooks)}
    <section class="card skoob-import"><div class="eyebrow">Sua estante</div><h3>Importar do Skoob</h3><p class="muted small">Traga os livros lidos do seu perfil para o BookClub.</p>
      <form data-form="import-skoob-public" class="form"><div class="field"><label for="skoob-username">Usuário do perfil público</label><input class="input" id="skoob-username" name="username" minlength="2" maxlength="100" required placeholder="Seu usuário no Skoob" autocomplete="off" /></div><button class="btn btn-secondary" type="submit">Importar livros lidos</button></form>
      <details class="skoob-session"><summary>Meu perfil exige login</summary><p class="muted small">Se o perfil público não estiver disponível, importe usando o token da sua própria sessão do Skoob. Ele será enviado apenas nesta solicitação e não será salvo pelo BookClub.</p><form class="form" data-form="import-skoob-session"><div class="field"><label for="skoob-token">Token da sessão do Skoob</label><input class="input" type="password" id="skoob-token" name="token" minlength="20" maxlength="2000" required autocomplete="off" /></div><button class="btn btn-secondary" type="submit">Importar com token</button></form></details>
    </section>${wishlistView(wishBooks)}<section class="profile-library">
      <div class="section-head">
        <div><div class="eyebrow">Histórico</div><h2>Sua biblioteca</h2><p class="muted small">Uma memória das histórias que já fizeram parte da sua jornada.</p></div>
        <select class="select" data-read-filter aria-label="Filtrar histórico por tema" style="max-width:240px"><option value="">Todos os temas</option>${themes.map((theme) => `<option value="${theme.id}" ${String(theme.id) === String(filterThemeId) ? "selected" : ""}>${escapeHtml(theme.name)}</option>`).join("")}</select>
      </div>
      ${readBooks.length ? `<div class="grid reading-timeline">${readBooks.map((book) => `<article class="card history-book-card">${bookCover(book, false, true)}<div><div class="badges">${book.themes.map((name) => `<span class="badge">${escapeHtml(name)}</span>`).join("")}</div><h3>${escapeHtml(book.title)}</h3><p class="muted small">${escapeHtml(book.author)} · ${book.page_count} páginas</p><button class="link-button" data-remove-read-book="${book.id}">Remover do histórico</button></div></article>`).join("")}</div>` : `<div class="empty"><h3>Sua estante ainda está vazia</h3><p>Explore o catálogo e marque os livros que você já leu.</p><button class="btn btn-primary" data-nav="#/explore">Explorar livros</button></div>`}
      <div class="section"><div class="section-head"><div><div class="eyebrow">Suas impressões</div><h3>Avaliações dos clubes</h3></div></div>
        ${reviews.length ? `<div class="grid">${reviews.map((review) => `<article class="card history-book-card">${bookCover(review, false, true)}<div><h3>${escapeHtml(review.title)}</h3><p class="muted small">${escapeHtml(review.author)} · ${escapeHtml(review.group_name)}</p><details class="review-details"><summary>Ver minha avaliação</summary><p class="review-rating">${review.rating}/5 ★</p>${review.review_text ? `<p class="review-text">${escapeHtml(review.review_text)}</p>` : `<p class="muted small">Sem avaliação em texto.</p>`}</details></div></article>`).join("")}</div>` : `<p class="muted small">Suas avaliações de leituras dos clubes aparecerão aqui.</p>`}
      </div>
    </section></div></div>`;
}
