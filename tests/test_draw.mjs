import assert from "node:assert/strict";
import { test } from "node:test";
import { drawBook } from "../frontend/js/draw.js";
import { authView } from "../frontend/js/views/auth.js";
import { administrationModal, groupView } from "../frontend/js/views/group.js";
import { profileView } from "../frontend/js/views/profile.js";

test("draws do not repeat before exhausting candidates, including across rounds", () => {
  const books = [1, 2, 3].map((id) => ({ id }));
  const seen = new Set();
  let previous = null;
  for (let round = 0; round < 10; round++) {
    const drawn = [];
    for (let i = 0; i < books.length; i++) {
      const book = drawBook(books, seen, previous);
      assert.notEqual(book.id, previous);
      drawn.push(book.id);
      previous = book.id;
    }
    assert.equal(new Set(drawn).size, books.length);
  }
});

test("empty and single-book pools are handled", () => {
  assert.equal(drawBook([], new Set()), null);
  const book = { id: 1 };
  assert.equal(drawBook([book], new Set([1]), 1), book);
});

test("a suggestion shows reroll and confirmation without becoming the current cycle", () => {
  const book = { id: 1, title: "Livro <teste>", author: "Autora", page_count: 100 };
  const group = { name: "Clube", my_role: "host", visibility: "public", theme_mode: "free", members: [], history: [], current_cycle: null };
  const preview = { candidates: [book], unread_total: 1, eligible_total: 1 };
  const html = groupView({ group, user: { id: 1 }, preview, drawnBook: book });
  assert.match(html, /Sortear outro/);
  assert.match(html, /Confirmar livro do mês/);
  assert.match(html, /Nenhum livro definido/);
  assert.match(html, /Livro &lt;teste&gt;/);
  assert.equal(group.current_cycle, null);
  assert.doesNotMatch(html, /Recalcular prévia|Ver prévia do cálculo/);
});

test("host can close an unfinished reading and then start the next draw", () => {
  const cycle = { id: 8, book: { title: "Livro", author: "Autora", page_count: 100 }, progress: [], all_finished: false, is_closed: false };
  const group = { name: "Clube", my_role: "host", members: [], history: [], current_cycle: cycle };
  const render = () => groupView({ group, user: { id: 1 }, preview: null });
  assert.doesNotMatch(render(), /data-action="select-cycle"/);
  assert.match(render(), /data-action="close-cycle"/);
  cycle.is_closed = true;
  assert.match(render(), /data-action="select-cycle"/);
  assert.doesNotMatch(render(), /data-action="close-cycle"/);
  cycle.is_closed = false;
  cycle.all_finished = true;
  assert.match(render(), /Todos terminaram!/);
  assert.match(render(), /data-action="select-cycle"/);
  assert.doesNotMatch(render(), /data-action="preview-selection"/);
  group.my_role = "member";
  assert.doesNotMatch(render(), /data-action="select-cycle"/);
});

test("ranking tab shows pages, percentage and completion highlight for all members", () => {
  const cycle = {
    book: { title: "Livro", author: "Autora", page_count: 100 },
    progress: [
      { user_id: 1, name: "Pedro", current_page: 80, percentage: 80, updated_at: "2026-10-14 10:00:02" },
      { user_id: 2, name: "Ana", current_page: 100, percentage: 100, updated_at: "2026-10-14 10:00:01" },
    ],
    all_finished: false,
  };
  const group = { name: "Clube", my_role: "member", members: [], history: [], current_cycle: cycle };
  const html = groupView({ group, user: { id: 1 }, activeTab: "ranking" });
  assert.match(html, /Ranking de progresso/);
  assert.match(html, /100 de 100 páginas/);
  assert.match(html, /✓ Concluído/);
  assert.ok(html.indexOf("Ana") < html.indexOf("Pedro"));
  assert.match(html, /data-group-tab="overview"/);
  assert.match(html, /data-group-tab="ranking"/);
});

test("history displays full start date in day month year format", () => {
  const group = {
    name: "Clube", my_role: "member", members: [], current_cycle: null,
    history: [{ cycle_key: "2026-10", created_at: "2026-10-14 12:34:56", book: { title: "Livro", author: "Autora", page_count: 100 } }],
  };
  const html = groupView({ group, user: { id: 1 } });
  assert.match(html, /Início:<\/strong> 14\/10\/2026/);
  assert.doesNotMatch(html, /2026-10/);
});

test("completed reading does not leave a persistent history notice in the club card", () => {
  const group = {
    name: "Clube", my_role: "member", members: [], history: [],
    current_cycle: {
      book: { title: "Livro", author: "Autora", page_count: 100 },
      progress: [{ user_id: 1, name: "Ana", current_page: 100, percentage: 100 }],
    },
  };
  const html = groupView({ group, user: { id: 1 } });
  assert.doesNotMatch(html, /Este livro foi adicionado ao seu histórico/);
});

test("profile owns book exploration and no longer offers the local-catalog selector", () => {
  const html = profileView({
    user: { name: "Ana", email: "ana@example.com", themes: [] }, themes: [], readBooks: [],
    externalBooks: [], externalQuery: "",
  });
  assert.match(html, /Explorar livros/);
  assert.match(html, /data-form="external-search"/);
  assert.match(html, /data-form="import-skoob-public"/);
  assert.match(html, /data-form="import-skoob-session"/);
  assert.doesNotMatch(html, /Marcar livro como lido|Lista copiada|import-read-list/);
});

test("account registration asks for preferences but not read books", () => {
  const html = authView({ mode: "register", themes: [{ id: 1, name: "Romance" }] });
  assert.match(html, /Temas que você gosta/);
  assert.doesNotMatch(html, /Livros que você já leu|read_book_ids/);
});

test("administration controls are visible only to the host and cannot target the host", () => {
  const group = { id: 7, name: "Clube", my_role: "host", history: [], members: [
    { id: 1, name: "Organizador", role: "host" },
    { id: 2, name: "Membro", role: "member" },
  ] };
  const html = groupView({ group, user: { id: 1 } });
  assert.match(html, /data-action="delete-group"/);
  assert.match(html, /data-remove-member="2"/);
  assert.doesNotMatch(html, /data-remove-member="1"/);
  group.my_role = "member";
  const memberHtml = groupView({ group, user: { id: 2 } });
  assert.doesNotMatch(memberHtml, /data-action="delete-group"|data-remove-member=/);
});

test("administration asks for confirmation with captured target ids and escaped names", () => {
  const group = { id: 7, name: "Clube <teste>" };
  const deletion = administrationModal(group);
  assert.match(deletion, /data-form="delete-group" data-group-id="7"/);
  assert.match(deletion, /não pode ser desfeita/);
  assert.match(deletion, /Cancelar/);
  assert.match(deletion, /Clube &lt;teste&gt;/);
  const removal = administrationModal(group, { id: 2, name: "<Membro>" });
  assert.match(removal, /data-form="remove-member" data-group-id="7" data-member-id="2"/);
  assert.match(removal, /&lt;Membro&gt;/);
  assert.match(removal, /perderá o acesso/);
});
