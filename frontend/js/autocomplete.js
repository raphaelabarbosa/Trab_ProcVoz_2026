import { endpoints } from "./api.js?v=20261029.1";
import { escapeHtml } from "./ui.js?v=20261111.1";

let timer = null;
let requestId = 0;
let suggestions = [];

function clear(input = document.querySelector("[data-external-search-input]")) {
  suggestions = [];
  const list = document.querySelector("[data-book-autocomplete]");
  if (list) {
    list.hidden = true;
    list.innerHTML = "";
  }
  if (input) input.setAttribute("aria-expanded", "false");
}

async function update(input) {
  const query = input.value.trim();
  if (query.length < 2) {
    clear(input);
    return;
  }

  const currentRequest = ++requestId;
  const list = input.closest(".catalog-search-field")?.querySelector("[data-book-autocomplete]");
  if (!list) return;

  list.hidden = false;
  list.innerHTML = '<div class="autocomplete-status small muted">Buscando sugestões…</div>';
  input.setAttribute("aria-expanded", "true");

  try {
    const books = await endpoints.searchExternalBooks(query, 8);
    if (currentRequest !== requestId || !input.isConnected || input.value.trim() !== query) return;

    suggestions = books;
    if (!books.length) {
      list.innerHTML = '<div class="autocomplete-status small muted">Nenhuma sugestão encontrada.</div>';
      return;
    }

    list.innerHTML = books.map((book, index) => `
      <button class="autocomplete-book" type="button" role="option" data-book-autocomplete-index="${index}">
        <span class="autocomplete-book-title">${escapeHtml(book.title)}</span>
        <span class="autocomplete-book-meta">${escapeHtml(book.author)}${book.first_publish_year ? ` • ${escapeHtml(book.first_publish_year)}` : ""}</span>
      </button>`).join("");
  } catch {
    if (currentRequest !== requestId || !input.isConnected) return;
    list.innerHTML = '<div class="autocomplete-status small muted">Não foi possível carregar sugestões agora.</div>';
  }
}

export function selectAutocompleteOption(event) {
  const option = event.target.closest("[data-book-autocomplete-index]");
  if (!option) return false;

  const book = suggestions[Number(option.dataset.bookAutocompleteIndex)];
  const input = document.querySelector("[data-external-search-input]");
  const form = input?.closest("form[data-form='external-search']");
  if (book && input && form) {
    input.value = book.title;
    requestId += 1;
    clear(input);
    form.requestSubmit();
  }
  return true;
}

export function bindExternalAutocomplete() {
  document.addEventListener("input", (event) => {
    const input = event.target.closest("[data-external-search-input]");
    if (!input) return;

    clearTimeout(timer);
    if (input.value.trim().length < 2) {
      requestId += 1;
      clear(input);
      return;
    }
    timer = setTimeout(() => update(input), 350);
  });

  document.addEventListener("focusout", (event) => {
    if (!event.target.matches("[data-external-search-input]")) return;
    setTimeout(() => {
      const active = document.activeElement;
      if (!active?.closest?.("[data-book-autocomplete]")) clear(event.target);
    }, 120);
  });
}
