import { endpoints, session } from "./api.js?v=20261029.1";
import { resetGroupSelection, resetPrivateState, state } from "./state.js?v=20261111.1";
import { celebrateCompletion, closeModal, escapeHtml, loading, modal, shell, toast } from "./ui.js?v=20261111.1";
import { drawBook } from "./draw.js?v=20261029.1";
import { authView } from "./views/auth.js?v=20261111.1";
import { createGroupModal, dashboardView, joinCodeModal } from "./views/dashboard.js?v=20261111.1";
import { administrationModal, chatMessagesView, groupView } from "./views/group.js?v=20261209.1";
import { bookDetailModal, exploreView } from "./views/explore.js?v=20261111.2";
import { profileView } from "./views/profile.js?v=20261111.3";
import { bindExternalAutocomplete, selectAutocompleteOption } from "./autocomplete.js?v=20261111.2";


const app = document.querySelector("#app");
let chatRefreshTimer = null;
let chatLoading = false;
let chatGeneration = 0;

function stopChatRefresh() {
  clearInterval(chatRefreshTimer);
  chatRefreshTimer = null;
  chatGeneration += 1;
  chatLoading = false;
}

function paintChatMessages() {
  const list = document.querySelector("[data-chat-messages]");
  if (!list) return;
  const followLatest = list.scrollHeight - list.scrollTop - list.clientHeight < 120;
  list.innerHTML = chatMessagesView(state.groupMessages, state.user.id, state.groupMessagesLoading);
  if (followLatest) list.scrollTop = list.scrollHeight;
}

async function loadChatMessages(groupId) {
  if (chatLoading) return;
  chatLoading = true;
  const generation = chatGeneration;
  try {
    let afterId = state.groupMessages.at(-1)?.id || 0;
    let changed = false;
    let incoming;
    do {
      incoming = await endpoints.groupMessages(groupId, afterId);
      if (generation !== chatGeneration || route().name !== "group" || route().id !== groupId || state.groupTab !== "chat") return;
      if (incoming.length) {
        const messages = new Map(state.groupMessages.map((message) => [message.id, message]));
        incoming.forEach((message) => messages.set(message.id, message));
        state.groupMessages = [...messages.values()].sort((a, b) => a.id - b.id).slice(-100);
        afterId = incoming.at(-1).id;
        changed = true;
      }
    } while (incoming.length === 100);
    const wasLoading = state.groupMessagesLoading;
    state.groupMessagesLoading = false;
    if (changed || wasLoading) paintChatMessages();
    const status = document.querySelector("[data-chat-status]");
    if (status) status.textContent = "";
  } catch (error) {
    if (generation === chatGeneration && state.groupTab === "chat") {
      state.groupMessagesLoading = false;
      paintChatMessages();
      const status = document.querySelector("[data-chat-status]");
      if (status) status.textContent = `Não foi possível atualizar a conversa. ${error.message}`;
    }
  } finally {
    if (generation === chatGeneration) chatLoading = false;
  }
}


function route() {
  const raw = location.hash.replace(/^#\/?/, "");
  const [first = "", second = ""] = raw.split("/");
  if (first === "clubs") return { name: "clubs" };
  if (first === "explore") return { name: "explore" };
  if (first === "profile") return { name: "profile" };
  if (first === "group" && Number(second)) return { name: "group", id: Number(second) };
  return { name: "home" };
}


async function loadPrivateSummary() {
  state.groups = await endpoints.groups();
}


function renderAuth() {
  app.innerHTML = authView({ mode: state.authMode, themes: state.themes });
}


function renderDashboard(clubsOnly = false) {
  app.innerHTML = shell({
    user: state.user,
    active: clubsOnly ? "groups" : "home",
    content: dashboardView({
      user: state.user,
      groups: state.groups,
      featuredGroup: state.dashboardFeaturedGroup,
      readBookCount: state.readBooks.length,
      clubsOnly,
    }),
  });
}

function renderExplore() {
  app.innerHTML = shell({
    user: state.user,
    active: "explore",
    content: exploreView({
      books: state.books,
      themes: state.themes,
      readBooks: state.readBooks,
      query: state.catalogQuery,
      themeId: state.catalogThemeId,
      externalBooks: state.externalBooks,
      externalQuery: state.externalQuery,
    }),
  });
}


function renderGroup() {
  app.innerHTML = shell({
    user: state.user,
    active: "groups",
    content: groupView({ group: state.currentGroup, user: state.user, preview: state.selectionPreview, drawnBook: state.drawnBook, activeTab: state.groupTab, messages: state.groupMessages, messagesLoading: state.groupMessagesLoading }),
  });
}

function showUpdatedGroup(group) {
  state.currentGroup = group;
  resetGroupSelection();
  renderGroup();
}

function activateGroupTab(tabId, restoreFocus = false) {
  if (!state.currentGroup) return;
  if (state.groupTab !== tabId) stopChatRefresh();
  state.groupTab = tabId;
  if (tabId === "chat" && !chatRefreshTimer) {
    state.groupMessages = [];
    state.groupMessagesLoading = true;
    const groupId = state.currentGroup.id;
    chatRefreshTimer = setInterval(() => {
      if (document.visibilityState === "visible") loadChatMessages(groupId);
    }, 6000);
    loadChatMessages(groupId);
  }
  renderGroup();
  if (restoreFocus) document.querySelector(`#club-tab-${tabId}`)?.focus();
}


function renderProfile() {
  const selectedTheme = state.themes.find((theme) => String(theme.id) === String(state.profileFilterThemeId));
  const filtered = selectedTheme
    ? state.readBooks.filter((book) => book.themes.includes(selectedTheme.name))
    : state.readBooks;
  app.innerHTML = shell({
    user: state.user,
    active: "profile",
    content: profileView({
      user: state.user,
      themes: state.themes,
      readBooks: filtered,
      filterThemeId: state.profileFilterThemeId,
      externalBooks: state.externalBooks,
      externalQuery: state.externalQuery,
    }),
  });
}

function renderExternalResults() {
  const page = route().name;
  if (page === "profile") renderProfile();
  else if (page === "explore") renderExplore();
  else renderDashboard(false);
}


async function renderRoute() {
  stopChatRefresh();
  if (!state.user) {
    renderAuth();
    return;
  }

  const current = route();
  try {
    if (current.name === "home") {
      app.innerHTML = shell({ user: state.user, active: "home", content: loading() });
      state.readBooks = await endpoints.readBooks();
      const mine = state.groups.filter((group) => group.my_role).slice(0, 8);
      const details = await Promise.allSettled(mine.map((group) => endpoints.group(group.id)));
      state.dashboardFeaturedGroup = details
        .filter((result) => result.status === "fulfilled")
        .map((result) => result.value)
        .find((group) => group.current_cycle && !group.current_cycle.is_closed) || null;
      renderDashboard(false);
      return;
    }
    if (current.name === "clubs") {
      renderDashboard(true);
      return;
    }
    if (current.name === "profile") {
      app.innerHTML = shell({ user: state.user, active: "profile", content: loading() });
      state.readBooks = await endpoints.readBooks();
      renderProfile();
      return;
    }
    if (current.name === "explore") {
      app.innerHTML = shell({ user: state.user, active: "explore", content: loading() });
      state.readBooks = await endpoints.readBooks();
      state.books = await endpoints.books({ search: state.catalogQuery, theme_id: state.catalogThemeId });
      renderExplore();
      return;
    }
    if (current.name === "group") {
      app.innerHTML = shell({ user: state.user, active: "groups", content: loading() });
      state.groupTab = "overview";
      state.groupMessages = [];
      showUpdatedGroup(await endpoints.group(current.id));
    }
  } catch (error) {
    toast(error.message, "error");
    if (current.name === "group") location.hash = "#/clubs";
  }
}


async function bootstrap() {
  app.innerHTML = loading();
  try {
    [state.themes, state.books] = await Promise.all([endpoints.themes(), endpoints.books()]);
    if (session.token) {
      try {
        state.user = await endpoints.me();
        await loadPrivateSummary();
      } catch {
        session.clear();
        resetPrivateState();
      }
    }
  } catch (error) {
    app.innerHTML = `<div class="loading"><div class="card"><h2>Não foi possível iniciar o BookClub</h2><p class="muted">${escapeHtml(error.message)}</p><p class="small">Confira se o backend FastAPI está ativo.</p></div></div>`;
    return;
  }
  await renderRoute();
}


document.addEventListener("click", async (event) => {
  if (event.target.closest(".skip-link")) {
    event.preventDefault();
    document.querySelector("#main-content")?.focus();
    return;
  }

  const removeMember = event.target.closest("[data-remove-member]");
  if (removeMember && state.currentGroup?.my_role === "host") {
    const member = state.currentGroup.members.find((item) => item.id === Number(removeMember.dataset.removeMember));
    if (member && member.role !== "host") modal(administrationModal(state.currentGroup, member));
    return;
  }
  const groupTab = event.target.closest("[data-group-tab]");
  if (groupTab && state.currentGroup) {
    activateGroupTab(groupTab.dataset.groupTab, true);
    return;
  }
  if (selectAutocompleteOption(event)) return;

  const nav = event.target.closest("[data-nav]");
  if (nav) {
    location.hash = nav.dataset.nav;
    return;
  }

  const open = event.target.closest("[data-open-group]");
  if (open) {
    location.hash = `#/group/${open.dataset.openGroup}`;
    return;
  }

  const join = event.target.closest("[data-join-group]");
  if (join) {
    try {
      const group = await endpoints.joinGroup(Number(join.dataset.joinGroup));
      await loadPrivateSummary();
      toast("Você entrou no clube.");
      location.hash = `#/group/${group.id}`;
    } catch (error) { toast(error.message, "error"); }
    return;
  }

  const removeRead = event.target.closest("[data-remove-read-book]");
  if (removeRead) {
    try {
      await endpoints.removeReadBook(Number(removeRead.dataset.removeReadBook));
      state.readBooks = await endpoints.readBooks();
      route().name === "explore" ? renderExplore() : renderProfile();
      toast("Livro removido do histórico.");
    } catch (error) { toast(error.message, "error"); }
    return;
  }

  const bookDetail = event.target.closest("[data-book-detail]");
  if (bookDetail) {
    const book = state.books.find((item) => item.id === Number(bookDetail.dataset.bookDetail));
    if (book) modal(bookDetailModal(book, state.readBooks.some((item) => item.id === book.id)));
    return;
  }

  const addRead = event.target.closest("[data-add-read-book]");
  if (addRead) {
    const bookId = Number(addRead.dataset.addReadBook);
    try {
      addRead.disabled = true;
      await endpoints.addReadBook(bookId);
      state.readBooks = await endpoints.readBooks();
      closeModal();
      route().name === "explore" ? renderExplore() : renderProfile();
      toast("Livro adicionado ao seu histórico.");
    } catch (error) {
      addRead.disabled = false;
      toast(error.message, "error");
    }
    return;
  }

  const importBook = event.target.closest("[data-import-book]");
  if (importBook) {
    const index = Number(importBook.dataset.importBook);
    const book = state.externalBooks[index];
    if (!book) return;
    try {
      importBook.disabled = true;
      const imported = await endpoints.importExternalBook(book);
      await endpoints.addReadBook(imported.id);
      [state.books, state.readBooks] = await Promise.all([endpoints.books(), endpoints.readBooks()]);
      state.externalBooks[index] = {
        ...book,
        already_imported: true,
        already_read: true,
        local_book_id: imported.id,
      };
      renderExternalResults();
      toast("Livro adicionado ao seu histórico de lidos.");
    } catch (error) {
      importBook.disabled = false;
      toast(error.message, "error");
    }
    return;
  }

  const action = event.target.closest("[data-action]")?.dataset.action;
  if (!action) return;

  if (action === "toggle-auth") {
    state.authMode = state.authMode === "login" ? "register" : "login";
    renderAuth();
  } else if (action === "logout") {
    stopChatRefresh();
    try {
      if (session.token) await endpoints.logout();
    } catch {
      // Local cleanup must still happen when the backend is unavailable.
    } finally {
      session.clear();
      resetPrivateState();
      location.hash = "#/";
      renderAuth();
    }
  } else if (action === "create-group") {
    modal(createGroupModal(state.themes));
  } else if (action === "join-code") {
    modal(joinCodeModal());
  } else if (action === "close-modal") {
    closeModal();
  } else if (action === "delete-group" && state.currentGroup?.my_role === "host") {
    modal(administrationModal(state.currentGroup));
  } else if (action === "close-cycle" && state.currentGroup?.my_role === "host" && state.currentGroup.current_cycle) {
    const button = event.target.closest("button");
    const groupId = state.currentGroup.id;
    const cycleId = state.currentGroup.current_cycle.id;
    try {
      button.disabled = true;
      await endpoints.closeCycle(groupId, cycleId);
      showUpdatedGroup(await endpoints.group(groupId));
      toast("Leitura encerrada. O progresso dos membros foi preservado.");
    } catch (error) { toast(error.message, "error"); }
    finally { if (button.isConnected) button.disabled = false; }
  } else if (action === "select-cycle" && state.currentGroup) {
    const button = event.target.closest("button");
    const groupId = state.currentGroup.id;
    try {
      button.disabled = true;
      const preview = await endpoints.previewSelection(groupId);
      if (!state.user || route().name !== "group" || route().id !== groupId) return;
      state.selectionPreview = preview;
      state.drawnBook = drawBook(preview.candidates, state.drawnBookIds, state.drawnBook?.id);
      renderGroup();
    } catch (error) { toast(error.message, "error"); }
    finally { if (button.isConnected) button.disabled = false; }
  } else if (action === "confirm-draw" && state.currentGroup && state.drawnBook) {
    const button = event.target.closest("button");
    const groupId = state.currentGroup.id;
    const bookId = state.drawnBook.id;
    try {
      button.disabled = true;
      await endpoints.selectCycle(groupId, null, bookId, state.currentGroup.current_cycle?.id);
      showUpdatedGroup(await endpoints.group(groupId));
      toast("Livro do ciclo definido.");
    } catch (error) { toast(error.message, "error"); }
    finally { if (button.isConnected) button.disabled = false; }
  }
});

document.addEventListener("keydown", (event) => {
  const tab = event.target.closest('[role="tab"][data-group-tab]');
  if (!tab || !["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key)) return;

  const tabs = [...tab.closest('[role="tablist"]').querySelectorAll('[role="tab"]')];
  const currentIndex = tabs.indexOf(tab);
  const nextIndex = event.key === "Home" ? 0
    : event.key === "End" ? tabs.length - 1
      : (currentIndex + (event.key === "ArrowRight" ? 1 : -1) + tabs.length) % tabs.length;
  event.preventDefault();
  activateGroupTab(tabs[nextIndex].dataset.groupTab, true);
});


document.addEventListener("change", (event) => {
  if (event.target.matches("[data-theme-mode]")) {
    const form = event.target.closest("form");
    const fixed = form?.querySelector("[data-fixed-theme]");
    const preferencesNotice = form?.querySelector("[data-preferences-notice]");
    if (fixed) fixed.hidden = event.target.value !== "fixed";
    if (preferencesNotice) preferencesNotice.hidden = event.target.value !== "rotating_match";
  }
  if (event.target.matches("[data-read-filter]")) {
    state.profileFilterThemeId = event.target.value;
    renderProfile();
  }
});

document.addEventListener("error", (event) => {
  const image = event.target;
  if (!(image instanceof HTMLImageElement) || !image.matches("[data-book-cover]")) return;
  image.hidden = true;
  const fallback = image.nextElementSibling;
  if (fallback) fallback.hidden = false;
}, true);


document.addEventListener("submit", async (event) => {
  const form = event.target.closest("form[data-form]");
  if (!form) return;
  event.preventDefault();
  const submit = form.querySelector('button[type="submit"]');
  if (submit) submit.disabled = true;
  const data = new FormData(form);

  try {
    switch (form.dataset.form) {
      case "delete-group": {
        const groupId = Number(form.dataset.groupId);
        await endpoints.deleteGroup(groupId);
        closeModal();
        state.groups = state.groups.filter((group) => group.id !== groupId);
        if (state.currentGroup?.id === groupId) {
          state.currentGroup = null;
          resetGroupSelection();
        }
        location.hash = "#/clubs";
        await renderRoute();
        toast("Clube excluído.");
        break;
      }
      case "remove-member": {
        const groupId = Number(form.dataset.groupId);
        await endpoints.removeMember(groupId, Number(form.dataset.memberId));
        closeModal();
        const group = await endpoints.group(groupId);
        state.groups = state.groups.map((item) => item.id === groupId ? { ...item, member_count: group.members.length } : item);
        if (state.user && route().name === "group" && route().id === groupId) {
          showUpdatedGroup(group);
        }
        toast("Membro removido do clube.");
        break;
      }
      case "auth": {
        const wasRegister = state.authMode === "register";
        const payload = { email: data.get("email"), password: data.get("password") };
        const result = wasRegister
          ? await endpoints.register({
              ...payload,
              name: data.get("name"),
              theme_ids: data.getAll("theme_ids").map(Number),
            })
          : await endpoints.login(payload);
        session.token = result.token;
        state.user = await endpoints.me();
        await loadPrivateSummary();
        state.authMode = "login";
        location.hash = "#/";
        await renderRoute();
        toast(wasRegister ? "Conta criada." : "Login realizado.");
        break;
      }
      case "create-group": {
        const mode = data.get("theme_mode");
        const group = await endpoints.createGroup({
          name: data.get("name"),
          description: data.get("description"),
          visibility: data.get("visibility"),
          theme_mode: mode,
          fixed_theme_id: mode === "fixed" ? Number(data.get("fixed_theme_id")) : null,
        });
        closeModal();
        await loadPrivateSummary();
        location.hash = `#/group/${group.id}`;
        toast("Clube criado.");
        break;
      }
      case "join-code": {
        const group = await endpoints.joinByCode(data.get("invite_code"));
        closeModal();
        await loadPrivateSummary();
        location.hash = `#/group/${group.id}`;
        toast("Você entrou no clube.");
        break;
      }
      case "progress": {
        const groupId = state.currentGroup.id;
        const result = await endpoints.updateProgress(groupId, data.get("current_page"), state.currentGroup.current_cycle.id);
        state.currentGroup.current_cycle = result;
        renderGroup();
        if (result.completed_now) celebrateCompletion(result.book.title);
        else toast("Progresso atualizado.");
        break;
      }
      case "chat-message": {
        const groupId = state.currentGroup?.id;
        const content = String(data.get("content") || "").trim();
        if (!groupId || !content || state.groupTab !== "chat") break;
        const message = await endpoints.postGroupMessage(groupId, content);
        if (route().name === "group" && route().id === groupId && state.groupTab === "chat") {
          if (!state.groupMessages.some((item) => item.id === message.id)) state.groupMessages.push(message);
          state.groupMessages.sort((a, b) => a.id - b.id);
          state.groupMessages = state.groupMessages.slice(-100);
          state.groupMessagesLoading = false;
          form.reset();
          paintChatMessages();
          form.querySelector("textarea")?.focus();
        }
        break;
      }
      case "profile": {
        state.user = await endpoints.updateProfile({
          name: data.get("name"),
          theme_ids: data.getAll("theme_ids").map(Number),
        });
        renderProfile();
        toast("Perfil salvo.");
        break;
      }
      case "manual-cycle": {
        const bookId = Number(data.get("book_id"));
        await endpoints.selectCycle(state.currentGroup.id, null, bookId, state.currentGroup.current_cycle?.id);
        showUpdatedGroup(await endpoints.group(state.currentGroup.id));
        toast("Livro definido pelo host.");
        break;
      }
      case "external-search": {
        const query = String(data.get("q") || "").trim();
        state.externalQuery = query;
        state.externalBooks = await endpoints.searchExternalBooks(query);
        renderExternalResults();
        if (!state.externalBooks.length) toast("Nenhum livro com páginas válidas foi encontrado.", "error");
        break;
      }
      case "import-skoob-public":
      case "import-skoob-session": {
        const result = form.dataset.form === "import-skoob-public"
          ? await endpoints.importSkoobPublic(String(data.get("username") || "").trim())
          : await endpoints.importSkoobSession(String(data.get("token") || "").trim());
        [state.books, state.readBooks] = await Promise.all([endpoints.books(), endpoints.readBooks()]);
        renderProfile();
        toast(`${result.marked_read || 0} livro(s) importado(s) do Skoob. ${result.found || 0} encontrado(s).`);
        break;
      }
      case "catalog-search": {
        state.catalogQuery = String(data.get("search") || "").trim();
        state.catalogThemeId = String(data.get("theme_id") || "");
        state.books = await endpoints.books({ search: state.catalogQuery, theme_id: state.catalogThemeId });
        renderExplore();
        break;
      }
    }
  } catch (error) {
    toast(error.message, "error");
  } finally {
    if (submit?.isConnected) submit.disabled = false;
  }
});


bindExternalAutocomplete();
document.addEventListener("visibilitychange", () => {
  if (document.visibilityState === "visible" && state.groupTab === "chat" && state.currentGroup && route().name === "group") {
    loadChatMessages(state.currentGroup.id);
  }
});
window.addEventListener("hashchange", renderRoute);
window.addEventListener("bookclub:auth-expired", () => {
  stopChatRefresh();
  resetPrivateState();
  renderAuth();
  toast("Sua sessão expirou. Entre novamente.", "error");
});

bootstrap();

