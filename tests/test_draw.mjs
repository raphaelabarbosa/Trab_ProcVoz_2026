import assert from "node:assert/strict";
import { test } from "node:test";
import { drawBook } from "../frontend/js/draw.js";
import { authView } from "../frontend/js/views/auth.js";
import { administrationModal, chatMessagesView, eventModal, fixedThemesModal, groupView, memberProfileModal, pollModal } from "../frontend/js/views/group.js";
import { createGroupModal, dashboardView } from "../frontend/js/views/dashboard.js";
import { profileView } from "../frontend/js/views/profile.js";

test("cycle reviews are displayed safely and editable only when eligible", () => {
  const cycle = { id: 8, created_at: "2026-10-14", book: { title: "Livro", author: "Autor", page_count: 100 }, progress: [{ user_id: 1, completed_at: "2026-10-15" }], reviews: [{ user_id: 1, name: "<Ana>", rating: 4, review_text: "<Gostei>" }] };
  const group = { name: "Clube", my_role: "member", members: [], history: [cycle], current_cycle: null };
  const render = (id) => groupView({ group, user: { id }, activeTab: "history" });
  assert.match(render(1), /Atualizar avaliação/);
  assert.match(render(1), /&lt;Ana&gt;/);
  assert.match(render(1), /&lt;Gostei&gt;/);
  assert.doesNotMatch(render(2), /data-form="cycle-review"/);
  cycle.is_closed = true;
  assert.match(render(2), /data-form="cycle-review"/);
  const profile = profileView({ user: { name: "Ana", email: "", themes: [] }, themes: [], readBooks: [], reviews: [{ title: "Livro", author: "Autor", group_name: "<Clube>", rating: 4, review_text: "<Gostei>" }] });
  assert.match(profile, /&lt;Clube&gt;/);
  assert.match(profile, /&lt;Gostei&gt;/);
});

test("host can select and edit multiple fixed themes and sees them in the preview", () => {
  const themes = [{ id: 1, name: "Fantasia" }, { id: 2, name: "Mistério <teste>" }];
  const group = { id: 5, name: "Clube", my_role: "host", theme_mode: "fixed", fixed_themes: themes, members: [], history: [], current_cycle: null };
  assert.match(createGroupModal(themes), /name="fixed_theme_ids"/);
  assert.match(fixedThemesModal(group, themes), /value="2" checked/);
  const admin = groupView({ group, user: { id: 1 }, activeTab: "admin", preview: { themes, candidates: [], unread_total: 0, eligible_total: 0 } });
  assert.match(admin, /data-action="edit-fixed-themes"/);
  assert.match(admin, /Fantasia, Mistério &lt;teste&gt;/);
  group.my_role = "member";
  assert.doesNotMatch(groupView({ group, user: { id: 2 }, activeTab: "admin" }), /data-action="edit-fixed-themes"/);
});

test("chat polls display escaped options, votes and host creation controls", () => {
  const poll = { id: 8, multiple: true, options: [{ id: 3, text: "<Livro>", voters: [{ name: "<Ana>" }], selected: true }] };
  const html = chatMessagesView([{ poll_id: 8, user_id: 1, author: "Host", created_at: "2026-12-10", content: "Qual?" }], 1, false, [poll]);
  assert.match(html, /type="checkbox"/);
  assert.match(html, /&lt;Livro&gt;/);
  assert.match(html, /&lt;Ana&gt;/);
  assert.match(html, /checked/);
  assert.match(html, /Retirar meu voto/);
  assert.match(pollModal(), /Permitir múltiplas respostas/);
  const group = { name: "Clube", my_role: "host", chat_enabled: true, members: [], history: [], current_cycle: null };
  assert.match(groupView({ group, user: { id: 1 }, activeTab: "chat" }), /Criar enquete/);
  group.my_role = "member";
  assert.doesNotMatch(groupView({ group, user: { id: 1 }, activeTab: "chat" }), /Criar enquete/);
});

test("calendar displays events by day with expandable details and attendance", () => {
  const group = { name: "Clube", my_role: "host", members: [], history: [], current_cycle: null };
  const events = [{ id: 5, title: "<Encontro>", description: "<Descrição>", starts_at: "2027-02-14T19:30", my_response: "maybe", responses: { going: [], not_going: [], maybe: [{ name: "Ana" }] } }];
  const html = groupView({ group, user: { id: 1 }, activeTab: "calendar", calendarMonth: "2027-02", calendarEventId: 5, events });
  assert.match(html, /data-calendar-event="5" aria-expanded="true"/);
  assert.match(html, /&lt;Encontro&gt;/);
  assert.match(html, /&lt;Descrição&gt;/);
  assert.match(html, /14\/02\/2027 às 19:30/);
  assert.match(html, /data-event-response="maybe"[^>]*aria-pressed="true"/);
  assert.match(html, /Adicionar evento/);
  assert.match(eventModal({ ...group, id: 1 }), /datetime-local/);
  group.my_role = "member";
  assert.doesNotMatch(groupView({ group, user: { id: 1 }, activeTab: "calendar", calendarMonth: "2027-02", events }), /Adicionar evento/);
});

test("chat moderation controls are restricted to the host and reflect permissions", () => {
  const group = {
    name: "Clube", my_role: "host", chat_enabled: true, my_chat_muted: false,
    members: [{ id: 1, name: "Host", role: "host" }, { id: 2, name: "Membro", role: "member", chat_muted: false }],
    history: [], current_cycle: null,
  };
  const render = (tab, id = 1) => groupView({ group, user: { id }, activeTab: tab });
  assert.match(render("chat"), /data-action="toggle-chat">Desativar chat/);
  assert.match(render("members"), /data-mute-member="2"/);
  assert.doesNotMatch(render("members"), /data-mute-member="1"/);
  group.members[1].chat_muted = true;
  assert.match(render("members"), /Reativar mensagens de Membro/);
  group.chat_enabled = false;
  assert.match(render("chat"), /Ativar chat/);
  assert.match(render("chat"), /Apenas o organizador pode enviar mensagens/);
  assert.doesNotMatch(render("chat"), /<textarea[^>]*disabled/);
  assert.doesNotMatch(render("chat"), /data-action="create-poll"[^>]*disabled/);
  group.my_role = "member";
  group.my_chat_muted = false;
  assert.match(render("chat", 2), /<textarea[^>]*disabled/);
  group.chat_enabled = true;
  group.my_chat_muted = true;
  assert.match(render("chat", 2), /Você foi silenciado pelo organizador/);
  assert.match(render("chat", 2), /<textarea[^>]*disabled/);
  assert.doesNotMatch(render("chat", 2), /data-action="toggle-chat"/);
  assert.doesNotMatch(render("members", 2), /data-mute-member/);
});

test("club names distinguish hosts and other members", () => {
  const html = dashboardView({
    user: { id: 1, name: "Ana" },
    groups: [
      { id: 1, name: "Organizado por mim", my_role: "host", member_count: 1, visibility: "public", theme_mode: "free" },
      { id: 2, name: "Onde participo", my_role: "member", member_count: 2, visibility: "public", theme_mode: "free" },
    ],
  });
  assert.match(html, /Seu clube/);
  assert.match(html, /Você participa/);
  assert.equal((html.match(/Seu clube/g) || []).length, 1);
});

test("club member names open a safe profile summary", () => {
  const group = {
    id: 4, name: "Clube", my_role: "member", visibility: "public", theme_mode: "free",
    members: [{ id: 1, name: "<Ana>", role: "host" }, { id: 2, name: "Bia", role: "member" }],
    history: [], current_cycle: null,
  };
  const members = groupView({ group, user: { id: 2 }, activeTab: "members" });
  assert.match(members, /data-member-profile="1"/);
  assert.match(members, /&lt;Ana&gt;/);
  const modal = memberProfileModal({
    name: "<Ana>", role: "host", joined_at: "2026-12-10",
    themes: [{ id: 1, name: "<Fantasia>" }],
    read_books: [{ id: 7, title: "<Dom>", author: "Autor", finished_at: "2026-01-02", themes: ["Clássico"] }],
  }, "Clube");
  assert.match(modal, /&lt;Ana&gt;/);
  assert.match(modal, /&lt;Fantasia&gt;/);
  assert.match(modal, /Histórico de livros/);
  assert.match(modal, /&lt;Dom&gt;/);
  assert.match(modal, /02\/01\/2026/);
  assert.doesNotMatch(modal, /email/);
});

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
  assert.match(html, /data-member-profile="1"/);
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
