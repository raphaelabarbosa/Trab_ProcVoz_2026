import assert from "node:assert/strict";
import test from "node:test";

const delay = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

test("external book suggestions support keyboard, mouse, escape and stale responses", async () => {
  const listeners = new Map();
  const attributes = new Map();
  const options = [];
  const form = { submissions: 0, requestSubmit() { this.submissions += 1; } };
  const field = {
    querySelector(selector) {
      return selector === "[data-book-autocomplete]" ? list : input;
    },
    querySelectorAll() {
      return options;
    },
  };
  const list = {
    hidden: true,
    markup: "",
    set innerHTML(markup) {
      this.markup = markup;
      options.length = 0;
      for (const match of markup.matchAll(/data-book-autocomplete-index="(\d+)"/g)) {
        const index = match[1];
        const optionAttributes = new Map();
        options.push({
          id: `book-autocomplete-option-${index}`,
          dataset: { bookAutocompleteIndex: index },
          classList: { toggle() {} },
          setAttribute(name, value) { optionAttributes.set(name, value); },
          getAttribute(name) { return optionAttributes.get(name); },
          scrollIntoView() {},
          closest(selector) {
            return selector === "[data-book-autocomplete-index]" ? this : field;
          },
        });
      }
    },
    get innerHTML() { return this.markup; },
  };
  const input = {
    isConnected: true,
    value: "",
    closest(selector) {
      if (selector === "[data-external-search-input]") return this;
      if (selector === ".catalog-search-field") return field;
      if (selector === "form[data-form='external-search']") return form;
      return null;
    },
    setAttribute(name, value) { attributes.set(name, value); },
    getAttribute(name) { return attributes.get(name); },
    removeAttribute(name) { attributes.delete(name); },
  };

  globalThis.localStorage = { removeItem() {} };
  globalThis.sessionStorage = { getItem() { return null; } };
  globalThis.document = {
    activeElement: input,
    querySelector() { return input; },
    addEventListener(name, handler) {
      listeners.set(name, [...(listeners.get(name) || []), handler]);
    },
  };

  const books = [
    { title: "A hora da estrela", author: "Clarice Lispector", first_publish_year: 1977 },
    { title: "Perto do coração selvagem", author: "Clarice Lispector", first_publish_year: 1943 },
  ];
  let resolvePending;
  const response = (data) => ({
    ok: true,
    status: 200,
    headers: new Headers({ "content-type": "application/json" }),
    json: async () => data,
  });
  globalThis.fetch = async (path) => {
    const query = new URL(path, "http://localhost").searchParams.get("q");
    if (query === "tardia") return new Promise((resolve) => { resolvePending = resolve; });
    return response(books);
  };

  const { bindExternalAutocomplete, selectAutocompleteOption } = await import("../frontend/js/autocomplete.js");
  bindExternalAutocomplete();
  const dispatch = (name, event) => {
    for (const listener of listeners.get(name) || []) listener(event);
  };
  const keydown = (key) => {
    const event = { target: input, key, defaultPrevented: false, preventDefault() { this.defaultPrevented = true; } };
    dispatch("keydown", event);
    return event;
  };

  input.value = "clarice";
  dispatch("input", { target: input });
  await delay(420);
  assert.equal(list.hidden, false);
  assert.equal(options.length, 2);
  assert.equal(keydown("ArrowUp").defaultPrevented, true);
  assert.equal(input.getAttribute("aria-activedescendant"), "book-autocomplete-option-1");
  assert.equal(options[1].getAttribute("aria-selected"), "true");
  assert.equal(keydown("Enter").defaultPrevented, true);
  assert.equal(form.submissions, 1);
  assert.equal(input.value, "Perto do coração selvagem");
  assert.equal(list.hidden, true);
  assert.equal(input.getAttribute("aria-activedescendant"), undefined);

  input.value = "clarice";
  dispatch("input", { target: input });
  await delay(420);
  assert.equal(selectAutocompleteOption({ target: options[0] }), true);
  assert.equal(form.submissions, 2);
  assert.equal(input.value, "A hora da estrela");

  input.value = "tardia";
  dispatch("input", { target: input });
  await delay(420);
  assert.equal(list.hidden, false);
  assert.equal(keydown("Escape").defaultPrevented, true);
  resolvePending(response(books));
  await delay(0);
  assert.equal(list.hidden, true);
  assert.equal(options.length, 0);
  assert.equal(input.getAttribute("aria-expanded"), "false");
});
