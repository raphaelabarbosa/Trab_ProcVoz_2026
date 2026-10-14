import assert from "node:assert/strict";
import { test } from "node:test";
import { drawBook } from "../frontend/js/draw.js";
import { administrationModal, groupView } from "../frontend/js/views/group.js";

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

test("next draw is available only when the current reading is finished by everyone", () => {
  const cycle = { book: { title: "Livro", author: "Autora", page_count: 100 }, progress: [], all_finished: false };
  const group = { name: "Clube", my_role: "host", members: [], history: [], current_cycle: cycle };
  const render = () => groupView({ group, user: { id: 1 }, preview: null });
  assert.doesNotMatch(render(), /data-action="select-cycle"/);
  cycle.all_finished = true;
  assert.match(render(), /Todos terminaram!/);
  assert.match(render(), /data-action="select-cycle"/);
  assert.doesNotMatch(render(), /data-action="preview-selection"/);
  group.my_role = "member";
  assert.doesNotMatch(render(), /data-action="select-cycle"/);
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
