import { endpoints } from "./api.js?v=20261029.1";
import { escapeHtml } from "./ui.js?v=20261111.1";

let timer = null;
let requestId = 0;
let suggestions = [];
let activeIndex = -1;

function clear(input) {
  clearTimeout(timer);
  requestId += 1;
  suggestions = [];
  activeIndex = -1;
  const list = input.closest(".catalog-search-field")?.querySelector("[data-book-autocomplete]");
  if (list) {
    list.hidden = true;
    list.innerHTML = "";
  }
  input.setAttribute("aria-expanded", "false");
  input.removeAttribute("aria-activedescendant");
}

function highlight(input, index) {
  const options = input.closest(".catalog-search-field")?.querySelectorAll("[data-book-autocomplete-index]") || [];
  if (!options.length) return;

  activeIndex = (index + options.length) % options.length;
  options.forEach((option, optionIndex) => {
    const selected = optionIndex === activeIndex;
    option.classList.toggle("is-active", selected);
    option.setAttribute("aria-selected", String(selected));
  });
  input.setAttribute("aria-activedescendant", options[activeIndex].id);
  options[activeIndex].scrollIntoView({ block: "nearest" });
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

  suggestions = [];
  activeIndex = -1;
  input.removeAttribute("aria-activedescendant");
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
      <button class="autocomplete-book" type="button" role="option" id="book-autocomplete-option-${index}" aria-selected="false" tabindex="-1" data-book-autocomplete-index="${index}">
        <span class="autocomplete-book-title">${escapeHtml(book.title)}</span>
        <span class="autocomplete-book-meta">${escapeHtml(book.author)}${book.first_publish_year ? ` • ${escapeHtml(book.first_publish_year)}` : ""}</span>
      </button>`).join("");
  } catch {
    if (currentRequest !== requestId || !input.isConnected) return;
    suggestions = [];
    list.innerHTML = '<div class="autocomplete-status small muted">Não foi possível carregar sugestões agora.</div>';
  }
}

function choose(input, index) {
  const book = suggestions[index];
  const form = input?.closest("form[data-form='external-search']");
  if (!book || !form) return false;

  input.value = book.title;
  clear(input);
  form.requestSubmit();
  return true;
}

export function selectAutocompleteOption(event) {
  const option = event.target.closest("[data-book-autocomplete-index]");
  if (!option) return false;
  return choose(option.closest(".catalog-search-field")?.querySelector("[data-external-search-input]"), Number(option.dataset.bookAutocompleteIndex));
}

export function bindExternalAutocomplete() {
  document.addEventListener("input", (event) => {
    const input = event.target.closest("[data-external-search-input]");
    if (!input) return;

    clear(input);
    if (input.value.trim().length < 2) return;
    timer = setTimeout(() => update(input), 350);
  });

  document.addEventListener("keydown", (event) => {
    const input = event.target.closest("[data-external-search-input]");
    if (!input) return;
    const list = input.closest(".catalog-search-field")?.querySelector("[data-book-autocomplete]");
    if (!list || list.hidden) return;

    if (event.key === "Escape") {
      event.preventDefault();
      clear(input);
    } else if (suggestions.length && ["ArrowDown", "ArrowUp"].includes(event.key)) {
      event.preventDefault();
      highlight(input, activeIndex < 0 && event.key === "ArrowUp" ? suggestions.length - 1 : activeIndex + (event.key === "ArrowDown" ? 1 : -1));
    } else if (event.key === "Enter" && activeIndex >= 0) {
      event.preventDefault();
      choose(input, activeIndex);
    }
  });

  document.addEventListener("focusout", (event) => {
    if (!event.target.matches("[data-external-search-input]")) return;
    setTimeout(() => {
      const active = document.activeElement;
      if (!active?.closest?.("[data-book-autocomplete]")) clear(event.target);
    }, 120);
  });
}
