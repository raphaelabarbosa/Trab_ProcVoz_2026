import { bookCover, escapeHtml } from "../ui.js?v=20261111.1";

export function wishlistButton(bookId, saved, external = false) {
  const field = external ? "data-save-external-wish" : "data-save-wish";
  return `<button class="btn btn-ghost btn-compact" type="button" ${field}="${bookId}" ${saved ? "disabled" : ""}>${saved ? "Na lista Quero ler" : "Quero ler"}</button>`;
}

export function wishlistView(books) {
  return `<section class="profile-wishlist" aria-labelledby="wishlist-title">
    <div class="section-head"><h2 id="wishlist-title">Quero ler</h2><span class="section-count">${books.length} ${books.length === 1 ? "livro" : "livros"}</span></div>
    ${books.length ? `<div class="grid reading-timeline">${books.map((book) => `<article class="card history-book-card">
      ${bookCover(book, false, true)}
      <div><h3>${escapeHtml(book.title)}</h3><p class="muted small">${escapeHtml(book.author)} · ${book.page_count} páginas</p>
      <div class="card-actions"><button class="btn btn-secondary btn-compact" type="button" data-add-read-book="${book.id}">Marcar como lido</button><button class="link-button" type="button" data-remove-wish="${book.id}">Remover da lista</button></div></div>
    </article>`).join("")}</div>` : '<p class="empty">Salve livros do catálogo para encontrar suas próximas leituras aqui.</p>'}
  </section>`;
}
