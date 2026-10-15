import { bookCover, escapeHtml } from "../ui.js";

export function profileView({ user, themes, readBooks, catalogBooks, filterThemeId = "", allReadBooks = readBooks }) {
  const selectedThemes = new Set(user.themes.map((theme) => theme.id));
  const readIds = new Set(allReadBooks.map((book) => book.id));
  const addable = catalogBooks.filter((book) => !readIds.has(book.id)).slice(0, 20);
  return `
    <div class="topbar">
      <div><div class="eyebrow">Sua conta</div><h2>Perfil de leitura</h2><p class="muted">Preferências e histórico alimentam o cálculo dos clubes em que você participa.</p></div>
    </div>
    <div class="split">
      <section class="card">
        <div class="eyebrow">Preferências</div><h3>Dados e temas favoritos</h3>
        <form class="form" data-form="profile">
          <div class="field"><label>Nome</label><input class="input" name="name" required minlength="2" value="${escapeHtml(user.name)}" /></div>
          <div class="field"><label>E-mail</label><input class="input" value="${escapeHtml(user.email)}" disabled /></div>
          <div class="field"><label>Temas que você gosta</label><div class="check-grid">${themes.map((theme) => `<label class="check-chip"><input type="checkbox" name="theme_ids" value="${theme.id}" ${selectedThemes.has(theme.id) ? "checked" : ""}/><span>${escapeHtml(theme.name)}</span></label>`).join("")}</div></div>
          <button class="btn btn-primary" type="submit">Salvar perfil</button>
        </form>
      </section>
      <section class="card">
        <div class="eyebrow">Adicionar histórico</div><h3>Marcar livro como lido</h3>
        ${addable.length ? `<form class="form" data-form="add-read-book"><select class="select" name="book_id" required><option value="">Selecione um livro…</option>${addable.map((book) => `<option value="${book.id}">${escapeHtml(book.title)} — ${escapeHtml(book.author)}</option>`).join("")}</select><button class="btn btn-secondary" type="submit">Adicionar ao histórico</button></form>` : `<p class="muted small">Todos os livros deste catálogo local já estão no seu histórico.</p>`}
      </section>
    </div>
    <section class="card section">
      <div class="eyebrow">Importar histórico</div><h3>Skoob</h3>
      <p class="muted small">Importe de uma vez os livros que estão na sua estante <strong>Lidos</strong> do Skoob. O token da sua sessão é usado somente durante a importação e não fica salvo no BookClub.</p>
      <form class="form" data-form="import-skoob">
        <div class="field"><label>Token da sessão do Skoob</label><input class="input" type="password" name="token" required minlength="20" autocomplete="off" placeholder="Cole o valor do cabeçalho Authorization" /></div>
        <div class="form-actions">
          <button class="btn btn-secondary" type="submit">Importar livros lidos</button>
          <a class="link-button" href="https://www.skoob.com.br" target="_blank" rel="noreferrer">Abrir Skoob</a>
        </div>
        <details class="small muted">
          <summary>Como encontrar o token?</summary>
          <p>Entre no Skoob, pressione F12, abra a aba <strong>Rede/Network</strong> e depois acesse sua <strong>Estante</strong>. Procure uma requisição chamada <strong>bookshelf</strong>, abra <strong>Cabeçalhos/Headers</strong> e copie o valor de <strong>Authorization</strong>.</p>
        </details>
      </form>
    </section>
    <section class="section">
      <div class="section-head">
        <div><div class="eyebrow">Histórico</div><h2>Livros lidos</h2></div>
        <select class="select" data-read-filter style="max-width:240px"><option value="">Todos os temas</option>${themes.map((theme) => `<option value="${theme.id}" ${String(theme.id) === String(filterThemeId) ? "selected" : ""}>${escapeHtml(theme.name)}</option>`).join("")}</select>
      </div>
      ${readBooks.length ? `<div class="grid">${readBooks.map((book) => `<article class="card history-book-card">${bookCover(book, false, true)}<div><div class="badges">${book.themes.map((name) => `<span class="badge">${escapeHtml(name)}</span>`).join("")}</div><h3>${escapeHtml(book.title)}</h3><p class="muted small">${escapeHtml(book.author)} • ${book.page_count} páginas</p><button class="link-button" data-remove-read-book="${book.id}">Remover do histórico</button></div></article>`).join("")}</div>` : `<div class="empty">Nenhum livro encontrado para este filtro.</div>`}
    </section>`;
}
