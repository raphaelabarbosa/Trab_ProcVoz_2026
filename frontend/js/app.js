import { endpoints, session } from "./api.js?v=20261210.11";
import { resetGroupSelection, resetPrivateState, state } from "./state.js?v=20261210.10";
import { celebrateCompletion, closeModal, escapeHtml, loading, modal, shell, toast } from "./ui.js?v=20261210.8";
import { eventCalendar, eventLocalValue } from "./calendar.js";
import { drawBook } from "./draw.js?v=20261029.1";
import { authView } from "./views/auth.js?v=20261210.10";
import { createGroupModal, dashboardView, joinCodeModal, shareInviteModal } from "./views/dashboard.js?v=20261210.11";
import { administrationModal, cancelEventModal, chatMessagesView, chatPermissions, eventModal, fixedThemesModal, groupView, memberProfileModal, pollModal } from "./views/group.js?v=20261210.12";
import { bookDetailModal, exploreView } from "./views/explore.js?v=20261210.10";
import { profileView } from "./views/profile.js?v=20261210.10";
import { helpView } from "./views/help.js?v=20261210.8";
import { bindExternalAutocomplete, selectAutocompleteOption } from "./autocomplete.js?v=20261111.2";


const app = document.querySelector("#app");
let chatRefreshTimer = null;
let chatLoading = false;
let chatGeneration = 0;
let eventsGeneration = 0;
let chatAfterId = 0;
let chatHasOlder = false;

function isGroupTab(groupId, tab) {
  const current = route();
  return state.user && current.name === "group" && current.id === groupId &&
    state.currentGroup?.id === groupId && state.groupTab === tab;
}

function stopChatRefresh() {
  clearInterval(chatRefreshTimer);
  chatRefreshTimer = null;
  chatGeneration += 1;
  chatLoading = false;
  chatAfterId = 0;
  chatHasOlder = false;
}

function mergeChatMessages(incoming) {
  const messages = new Map(state.groupMessages.map((message) => [message.id, message]));
  incoming.forEach((message) => messages.set(message.id, message));
  state.groupMessages = [...messages.values()].sort((a, b) => a.id - b.id);
}

function paintChatMessages(prepending = false) {
  const list = document.querySelector("[data-chat-messages]");
  if (!list) return;
  const previousHeight = list.scrollHeight;
  const previousTop = list.scrollTop;
  const followLatest = list.scrollHeight - list.scrollTop - list.clientHeight < 120;
  list.innerHTML = chatMessagesView(state.groupMessages, state.user.id, state.groupMessagesLoading, state.groupPolls);
  if (prepending) list.scrollTop = previousTop + list.scrollHeight - previousHeight;
  else if (followLatest) list.scrollTop = list.scrollHeight;
  const older = document.querySelector('[data-action="older-chat"]');
  if (older) {
    if (!chatHasOlder && document.activeElement === older) list.focus({ preventScroll: true });
    older.hidden = !chatHasOlder;
  }
}

function updateChatPermissions(group) {
  state.currentGroup.chat_enabled = group.chat_enabled;
  state.currentGroup.my_chat_muted = group.my_chat_muted;
  state.currentGroup.members = group.members;
  const { disabled, restriction } = chatPermissions(group);
  const notice = document.querySelector("[data-chat-restriction]");
  if (notice) {
    notice.textContent = restriction;
    notice.hidden = !restriction;
  }
  const form = document.querySelector('[data-form="chat-message"]');
  if (form) {
    form.querySelector("textarea").disabled = disabled;
    form.querySelector('button[type="submit"]').disabled = disabled || form.dataset.sending === "true";
  }
  const toggle = document.querySelector('[data-action="toggle-chat"]');
  if (toggle) toggle.textContent = group.chat_enabled ? "Desativar chat" : "Ativar chat";
}

async function loadChatMessages(groupId) {
  if (chatLoading) return;
  chatLoading = true;
  const generation = chatGeneration;
  try {
    const group = await endpoints.group(groupId);
    if (generation !== chatGeneration || route().name !== "group" || route().id !== groupId || state.groupTab !== "chat") return;
    updateChatPermissions(group);
    let changed = false;
    let incoming;
    do {
      incoming = await endpoints.groupMessages(groupId, chatAfterId);
      if (generation !== chatGeneration || route().name !== "group" || route().id !== groupId || state.groupTab !== "chat") return;
      if (incoming.length) {
        if (chatAfterId === 0 && incoming.length === 100) chatHasOlder = true;
        mergeChatMessages(incoming);
        chatAfterId = incoming.at(-1).id;
        changed = true;
      }
    } while (incoming.length === 100);
    const polls = await endpoints.groupPolls(groupId);
    if (generation !== chatGeneration || route().name !== "group" || route().id !== groupId || state.groupTab !== "chat") return;
    const previousPolls = JSON.stringify(state.groupPolls);
    mergeChatPolls(polls);
    if (JSON.stringify(state.groupPolls) !== previousPolls) changed = true;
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


function mergeChatPolls(polls) {
  const existing = new Map(state.groupPolls.map((poll) => [poll.id, poll]));
  polls.forEach((poll) => existing.set(poll.id, poll));
  state.groupPolls = [...existing.values()];
}

async function loadOlderMessages(groupId, button) {
  const beforeId = state.groupMessages[0]?.id;
  if (!beforeId || button.disabled) return;
  const generation = chatGeneration;
  button.disabled = true;
  try {
    const older = await endpoints.olderGroupMessages(groupId, beforeId);
    if (generation !== chatGeneration || !isGroupTab(groupId, "chat")) return;
    const pollMessages = older.filter((message) => message.poll_id).map((message) => message.id);
    if (pollMessages.length) {
      const polls = await endpoints.groupPolls(groupId, pollMessages);
      if (generation !== chatGeneration || !isGroupTab(groupId, "chat")) return;
      mergeChatPolls(polls);
    }
    chatHasOlder = older.length === 100;
    mergeChatMessages(older);
    paintChatMessages(true);
  } catch (error) {
    if (generation === chatGeneration) toast(error.message, "error");
  } finally {
    if (button.isConnected) button.disabled = false;
  }
}

function route() {
  const raw = location.hash.replace(/^#\/?/, "");
  const [first = "", second = "", tab = "", month = "", eventId = ""] = raw.split("/");
  if (first === "clubs") return { name: "clubs" };
  if (first === "explore") return { name: "explore" };
  if (first === "profile") return { name: "profile" };
  if (first === "help" || ["help-clubs", "help-themes", "help-history", "help-reading"].includes(first)) {
    return { name: "help", section: first === "help" ? "" : first };
  }
  if (first === "invite" && /^[a-z0-9-]{4,64}$/i.test(second)) return { name: "invite", code: second };
  if (first === "group" && Number(second)) return { name: "group", id: Number(second), tab, month, eventId: Number(eventId) || null };
  return { name: "home" };
}


async function loadPrivateSummary() {
  state.groups = await endpoints.groups();
}


async function loadPersonalBooks() {
  const userId = state.user?.id;
  if (!userId) return;
  const [readBooks, wishBooks] = await Promise.all([endpoints.readBooks(), endpoints.wishlist()]);
  if (state.user?.id !== userId) return;
  state.readBooks = readBooks;
  state.wishBooks = wishBooks;
  const readIds = new Set(readBooks.map((book) => book.id));
  state.externalBooks = state.externalBooks.map((book) => book.local_book_id
    ? { ...book, already_read: readIds.has(book.local_book_id) }
    : book);
}


function renderAuth() {
  app.innerHTML = authView({ mode: state.authMode, themes: state.themes, hasInvite: route().name === "invite" });
}


function renderDashboard(clubsOnly = false, upcoming = []) {
  app.innerHTML = shell({
    user: state.user,
    active: clubsOnly ? "groups" : "home",
    content: dashboardView({
      user: state.user,
      groups: state.groups,
      featuredGroup: state.dashboardFeaturedGroup,
      readBookCount: state.readBooks.length,
      clubsOnly,
      upcoming,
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
      wishBooks: state.wishBooks,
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
    content: groupView({ group: state.currentGroup, user: state.user, preview: state.selectionPreview, drawnBook: state.drawnBook, activeTab: state.groupTab, messages: state.groupMessages, messagesLoading: state.groupMessagesLoading, hasOlderMessages: chatHasOlder, polls: state.groupPolls, events: state.groupEvents, eventsLoading: state.eventsLoading, calendarMonth: state.calendarMonth, calendarEventId: state.calendarEventId }),
  });
}

function showUpdatedGroup(group) {
  state.currentGroup = group;
  resetGroupSelection();
  renderGroup();
}

function currentMonth() {
  const today = new Date();
  return `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, "0")}`;
}

async function loadGroupEvents(groupId) {
  const generation = ++eventsGeneration;
  state.eventsLoading = true;
  try {
    const events = await endpoints.groupEvents(groupId);
    if (generation !== eventsGeneration || route().name !== "group" || route().id !== groupId || state.groupTab !== "calendar") return;
    state.groupEvents = events;
  } catch (error) {
    if (generation === eventsGeneration && route().name === "group" && route().id === groupId && state.groupTab === "calendar") toast(error.message, "error");
  } finally {
    if (generation === eventsGeneration && route().name === "group" && route().id === groupId && state.groupTab === "calendar") {
      state.eventsLoading = false;
      renderGroup();
    }
  }
}

async function submitPollVote(pollId, selected) {
  const groupId = state.currentGroup.id;
  document.querySelectorAll(`[data-poll-vote="${pollId}"], [data-poll-clear="${pollId}"]`).forEach((input) => { input.disabled = true; });
  chatGeneration += 1;
  chatLoading = false;
  try {
    const updated = await endpoints.voteGroupPoll(groupId, pollId, selected);
    if (route().name === "group" && route().id === groupId && state.groupTab === "chat") {
      chatGeneration += 1;
      chatLoading = false;
      state.groupPolls = state.groupPolls.map((poll) => poll.id === pollId ? updated : poll);
      paintChatMessages();
    }
  } catch (error) {
    toast(error.message, "error");
    paintChatMessages();
  }
}

function activateGroupTab(tabId, restoreFocus = false) {
  if (!state.currentGroup) return;
  if (state.groupTab !== tabId) stopChatRefresh();
  state.groupTab = tabId;
  if (tabId === "chat" && !chatRefreshTimer) {
    state.groupMessages = [];
    state.groupPolls = [];
    state.groupMessagesLoading = true;
    const groupId = state.currentGroup.id;
    chatRefreshTimer = setInterval(() => {
      if (document.visibilityState === "visible") loadChatMessages(groupId);
    }, 6000);
    loadChatMessages(groupId);
  }
  if (tabId === "calendar") {
    if (!state.calendarMonth) state.calendarMonth = currentMonth();
    loadGroupEvents(state.currentGroup.id);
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
      readBookCount: state.readBooks.length,
      wishBooks: state.wishBooks,
      reviews: state.cycleReviews,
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
}


async function renderRoute() {
  stopChatRefresh();
  if (document.querySelector("#modal-root [role=dialog]")) closeModal();
  eventsGeneration += 1;
  if (!state.user) {
    renderAuth();
    return;
  }

  const current = route();
  try {
    if (current.name === "home") {
      app.innerHTML = shell({ user: state.user, active: "home", content: loading() });
      const mine = state.groups.filter((group) => group.my_role).slice(0, 8);
      const [readBooks, upcoming, details] = await Promise.all([
        endpoints.readBooks(),
        endpoints.upcomingEvents().catch(() => []),
        Promise.allSettled(mine.map((group) => endpoints.group(group.id))),
      ]);
      if (!state.user || route().name !== "home") return;
      state.readBooks = readBooks;
      state.dashboardFeaturedGroup = details
        .filter((result) => result.status === "fulfilled")
        .map((result) => result.value)
        .find((group) => group.current_cycle && !group.current_cycle.is_closed) || null;
      renderDashboard(false, upcoming);
      return;
    }
    if (current.name === "clubs") {
      renderDashboard(true);
      return;
    }
    if (current.name === "invite") {
      renderDashboard(true);
      modal(joinCodeModal(current.code));
      return;
    }
    if (current.name === "profile") {
      app.innerHTML = shell({ user: state.user, active: "profile", content: loading() });
      const [reviews] = await Promise.all([endpoints.cycleReviews(), loadPersonalBooks()]);
      if (state.user && route().name === "profile") {
        state.cycleReviews = reviews;
        renderProfile();
      }
      return;
    }
    if (current.name === "help") {
      app.innerHTML = shell({ user: state.user, active: "help", content: helpView() });
      if (current.section) document.getElementById(current.section)?.scrollIntoView();
      return;
    }
    if (current.name === "explore") {
      app.innerHTML = shell({ user: state.user, active: "explore", content: loading() });
      const [books] = await Promise.all([
        endpoints.books({ search: state.catalogQuery, theme_id: state.catalogThemeId }),
        loadPersonalBooks(),
      ]);
      if (state.user && route().name === "explore") {
        state.books = books;
        renderExplore();
      }
      return;
    }
    if (current.name === "group") {
      app.innerHTML = shell({ user: state.user, active: "groups", content: loading() });
      state.groupTab = "overview";
      state.groupMessages = [];
      state.groupPolls = [];
      state.groupEvents = [];
      state.calendarMonth = currentMonth();
      state.calendarEventId = null;
      const group = await endpoints.group(current.id);
      const active = route();
      if (!state.user || active.name !== "group" || active.id !== current.id || active.tab !== current.tab ||
          active.month !== current.month || active.eventId !== current.eventId) return;
      showUpdatedGroup(group);
      if (current.tab === "calendar") {
        if (/^[1-9]\d{3}-(0[1-9]|1[0-2])$/.test(current.month)) state.calendarMonth = current.month;
        state.calendarEventId = current.eventId;
        activateGroupTab("calendar");
      }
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

  const clearPoll = event.target.closest("[data-poll-clear]");
  if (clearPoll && state.currentGroup && state.groupTab === "chat") {
    await submitPollVote(Number(clearPoll.dataset.pollClear), []);
    return;
  }
  const memberProfile = event.target.closest("[data-member-profile]");
  if (memberProfile && state.currentGroup) {
    const groupId = state.currentGroup.id;
    try {
      memberProfile.disabled = true;
      const profile = await endpoints.groupMemberProfile(groupId, Number(memberProfile.dataset.memberProfile));
      if (state.currentGroup?.id === groupId && route().name === "group" && route().id === groupId) {
        modal(memberProfileModal(profile, state.currentGroup.name));
      }
    } catch (error) {
      toast(error.message, "error");
    } finally {
      if (memberProfile.isConnected) memberProfile.disabled = false;
    }
    return;
  }
  const calendarStep = event.target.closest("[data-calendar-step]");
  if (calendarStep && state.currentGroup && state.groupTab === "calendar") {
    const [year, month] = state.calendarMonth.split("-").map(Number);
    const next = new Date(year, month - 1 + Number(calendarStep.dataset.calendarStep), 1);
    state.calendarMonth = `${next.getFullYear()}-${String(next.getMonth() + 1).padStart(2, "0")}`;
    state.calendarEventId = null;
    renderGroup();
    return;
  }
  const calendarEvent = event.target.closest("[data-calendar-event]");
  if (calendarEvent && state.groupTab === "calendar") {
    const id = Number(calendarEvent.dataset.calendarEvent);
    state.calendarEventId = state.calendarEventId === id ? null : id;
    renderGroup();
    return;
  }
  const eventResponse = event.target.closest("[data-event-response]");
  if (eventResponse && state.currentGroup && state.groupTab === "calendar") {
    const groupId = state.currentGroup.id;
    try {
      for (const button of document.querySelectorAll("[data-event-response]")) button.disabled = true;
      const updated = await endpoints.respondGroupEvent(groupId, Number(eventResponse.dataset.eventId), eventResponse.dataset.eventResponse);
      if (route().name === "group" && route().id === groupId && state.groupTab === "calendar") {
        eventsGeneration += 1;
        state.eventsLoading = false;
        state.groupEvents = state.groupEvents.map((item) => item.id === updated.id ? updated : item);
        renderGroup();
      }
    } catch (error) {
      toast(error.message, "error");
      for (const button of document.querySelectorAll("[data-event-response]")) button.disabled = false;
    }
    return;
  }
  const muteMember = event.target.closest("[data-mute-member]");
  if (muteMember && state.currentGroup?.my_role === "host") {
    const groupId = state.currentGroup.id;
    const member = state.currentGroup.members.find((item) => item.id === Number(muteMember.dataset.muteMember));
    if (!member || member.role === "host") return;
    try {
      muteMember.disabled = true;
      const group = await endpoints.setMemberChatMuted(groupId, member.id, !member.chat_muted);
      if (route().name === "group" && route().id === groupId) showUpdatedGroup(group);
      toast(member.chat_muted ? "Membro reativado no chat." : "Membro silenciado no chat.");
    } catch (error) { toast(error.message, "error"); }
    finally { if (muteMember.isConnected) muteMember.disabled = false; }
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
      await loadPersonalBooks();
      renderExternalResults();
      toast("Livro removido do histórico.");
    } catch (error) { toast(error.message, "error"); }
    return;
  }

  const bookDetail = event.target.closest("[data-book-detail]");
  if (bookDetail) {
    const book = state.books.find((item) => item.id === Number(bookDetail.dataset.bookDetail));
    if (book) modal(bookDetailModal(book, state.readBooks.some((item) => item.id === book.id), state.wishBooks.some((item) => item.id === book.id)));
    return;
  }

  const wishButton = event.target.closest("[data-save-wish], [data-save-external-wish], [data-remove-wish]");
  if (wishButton && state.user) {
    const userId = state.user.id;
    const externalBook = state.externalBooks[Number(wishButton.dataset.saveExternalWish)];
    const removing = wishButton.hasAttribute("data-remove-wish");
    let bookId = Number(wishButton.dataset.saveWish ?? wishButton.dataset.removeWish) || externalBook?.local_book_id;
    try {
      wishButton.disabled = true;
      if (!bookId && externalBook) {
        bookId = (await endpoints.importExternalBook(externalBook)).id;
        if (state.user?.id !== userId) return;
        state.externalBooks = state.externalBooks.map((book) => book.external_id === externalBook.external_id
          ? { ...book, local_book_id: bookId, already_imported: true }
          : book);
      }
      if (!bookId) return;
      if (removing) await endpoints.removeWishBook(bookId);
      else await endpoints.saveWishBook(bookId);
      if (state.user?.id !== userId) return;
      await loadPersonalBooks();
      if (state.user?.id !== userId) return;
      if (wishButton.closest("[role='dialog']") && wishButton.isConnected) closeModal();
      renderExternalResults();
      toast(removing ? "Livro removido da lista." : "Livro salvo na lista Quero ler.");
    } catch (error) {
      toast(error.message, "error");
    } finally {
      if (wishButton.isConnected) wishButton.disabled = false;
    }
    return;
  }

  const addRead = event.target.closest("[data-add-read-book]");
  if (addRead) {
    const bookId = Number(addRead.dataset.addReadBook);
    try {
      addRead.disabled = true;
      await endpoints.addReadBook(bookId);
      await loadPersonalBooks();
      if (addRead.closest("[role='dialog']") && addRead.isConnected) closeModal();
      renderExternalResults();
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
      [state.books] = await Promise.all([endpoints.books(), loadPersonalBooks()]);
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
  } else if (action === "edit-fixed-themes" && state.currentGroup?.my_role === "host" && state.currentGroup.theme_mode === "fixed") {
    modal(fixedThemesModal(state.currentGroup, state.themes));
  } else if (action === "join-code") {
    modal(joinCodeModal());
  } else if (action === "share-invite" && state.currentGroup?.my_role === "host" && state.currentGroup.invite_code) {
    const link = new URL(location.href);
    link.hash = `/invite/${encodeURIComponent(state.currentGroup.invite_code)}`;
    modal(shareInviteModal(link.href));
  } else if (action === "copy-invite") {
    const input = document.querySelector("#share-invite-link");
    if (!input) return;
    try {
      await navigator.clipboard.writeText(input.value);
      toast("Link copiado.");
    } catch {
      input.focus();
      input.select();
      toast("Selecione e copie o link do convite.");
    }
  } else if (action === "close-modal") {
    closeModal();
  } else if (action === "create-poll" && state.currentGroup?.my_role === "host") {
    modal(pollModal());
  } else if (action === "add-poll-option") {
    const container = document.querySelector("[data-poll-options]");
    const count = container.querySelectorAll('input[name="option"]').length;
    if (count < 12) {
      container.insertAdjacentHTML("beforeend", `<div class="field"><label for="poll-option-${count + 1}">Opção ${count + 1}</label><input class="input" id="poll-option-${count + 1}" name="option" maxlength="100" required /></div>`);
      container.lastElementChild.querySelector("input").focus();
    }
    if (count + 1 >= 12) event.target.closest("button").disabled = true;
  } else if (action === "create-event" && state.currentGroup?.my_role === "host") {
    modal(eventModal(state.currentGroup));
  } else if (action === "edit-event" || action === "cancel-event" || action === "download-event") {
    const scheduled = state.groupEvents.find((item) => item.id === state.calendarEventId);
    if (!scheduled || scheduled.canceled_at) return;
    if (action === "download-event") {
      const content = eventCalendar(scheduled, location.hostname);
      const url = URL.createObjectURL(new Blob([content], { type: "text/calendar;charset=utf-8" }));
      const link = Object.assign(document.createElement("a"), { href: url, download: `bookclub-evento-${scheduled.id}.ics` });
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    } else if (state.currentGroup?.my_role === "host") {
      modal(action === "edit-event" ? eventModal(state.currentGroup, scheduled) : cancelEventModal(state.currentGroup, scheduled));
    }
  } else if (action === "older-chat" && state.currentGroup) {
    await loadOlderMessages(state.currentGroup.id, event.target.closest("button"));
  } else if (action === "delete-group" && state.currentGroup?.my_role === "host") {
    modal(administrationModal(state.currentGroup));
  } else if (action === "toggle-chat" && state.currentGroup?.my_role === "host") {
    const button = event.target.closest("button");
    const groupId = state.currentGroup.id;
    const enabled = !state.currentGroup.chat_enabled;
    try {
      button.disabled = true;
      const group = await endpoints.setGroupChatEnabled(groupId, enabled);
      if (route().name === "group" && route().id === groupId && state.groupTab === "chat") {
        chatGeneration += 1;
        chatLoading = false;
        updateChatPermissions(group);
      }
      toast(enabled ? "Chat ativado." : "Chat desativado.");
    } catch (error) { toast(error.message, "error"); }
    finally { if (button.isConnected) button.disabled = false; }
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


document.addEventListener("change", async (event) => {
  if (event.target.matches("[data-poll-vote]") && state.currentGroup && state.groupTab === "chat") {
    const pollId = Number(event.target.dataset.pollVote);
    const options = [...document.querySelectorAll(`[data-poll-vote="${pollId}"]`)];
    const selected = options.filter((option) => option.checked).map((option) => Number(option.value));
    await submitPollVote(pollId, selected);
    return;
  }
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
  if (form.dataset.form === "chat-message") form.dataset.sending = "true";
  const data = new FormData(form);

  try {
    switch (form.dataset.form) {
      case "create-poll": {
        const groupId = state.currentGroup.id;
        await endpoints.createGroupPoll(groupId, {
          question: data.get("question"),
          options: data.getAll("option"),
          multiple: data.has("multiple"),
        });
        closeModal();
        if (route().name === "group" && route().id === groupId && state.groupTab === "chat") {
          chatGeneration += 1;
          chatLoading = false;
          await loadChatMessages(groupId);
        }
        toast("Enquete publicada.");
        break;
      }
      case "create-event":
      case "cancel-event": {
        const groupId = Number(form.dataset.groupId);
        const eventId = Number(form.dataset.eventId);
        const canceling = form.dataset.form === "cancel-event";
        const payload = {
          title: data.get("title"), description: data.get("description"), starts_at: data.get("starts_at"),
          time_zone: Intl.DateTimeFormat().resolvedOptions().timeZone,
          location: data.get("location"), duration_minutes: Number(data.get("duration_minutes")),
          cycle_id: Number(data.get("cycle_id")) || null,
        };
        const saved = canceling ? await endpoints.cancelGroupEvent(groupId, eventId)
          : eventId ? await endpoints.updateGroupEvent(groupId, eventId, payload)
          : await endpoints.createGroupEvent(groupId, payload);
        if (form.isConnected) closeModal();
        if (isGroupTab(groupId, "calendar")) {
          eventsGeneration += 1;
          state.eventsLoading = false;
          state.groupEvents = [...state.groupEvents.filter((item) => item.id !== saved.id), saved];
          state.calendarMonth = eventLocalValue(saved).slice(0, 7);
          state.calendarEventId = saved.id;
          renderGroup();
        }
        toast(canceling ? "Evento cancelado." : eventId ? "Evento atualizado." : "Evento criado.");
        break;
      }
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
        if (route().name === "invite" || route().name === "home") await renderRoute();
        else location.hash = "#/";
        toast(wasRegister ? "Conta criada." : "Login realizado.");
        break;
      }
      case "create-group": {
        const mode = data.get("theme_mode");
        const fixedThemeIds = data.getAll("fixed_theme_ids").map(Number);
        if (mode === "fixed" && !fixedThemeIds.length) throw new Error("Escolha pelo menos um tema fixo.");
        const group = await endpoints.createGroup({
          name: data.get("name"),
          description: data.get("description"),
          visibility: data.get("visibility"),
          theme_mode: mode,
          fixed_theme_ids: mode === "fixed" ? fixedThemeIds : null,
        });
        closeModal();
        await loadPrivateSummary();
        location.hash = `#/group/${group.id}`;
        toast("Clube criado.");
        break;
      }
      case "fixed-themes": {
        const groupId = Number(form.dataset.groupId);
        const fixedThemeIds = data.getAll("fixed_theme_ids").map(Number);
        if (!fixedThemeIds.length) throw new Error("Escolha pelo menos um tema fixo.");
        const group = await endpoints.updateFixedThemes(groupId, fixedThemeIds);
        closeModal();
        state.groups = state.groups.map((item) => item.id === groupId ? { ...item, fixed_themes: group.fixed_themes, fixed_theme_name: group.fixed_theme?.name } : item);
        if (route().name === "group" && route().id === groupId) showUpdatedGroup(group);
        toast("Temas fixos atualizados.");
        break;
      }
      case "join-code": {
        const group = await endpoints.joinByCode(data.get("invite_code"));
        closeModal();
        await loadPrivateSummary();
        if (route().name === "invite") location.replace(`#/group/${group.id}`);
        else location.hash = `#/group/${group.id}`;
        toast("Você entrou no clube.");
        break;
      }
      case "progress": {
        const groupId = state.currentGroup.id;
        const result = await endpoints.updateProgress(groupId, data.get("current_page"), state.currentGroup.current_cycle.id);
        if (route().name === "group" && route().id === groupId) showUpdatedGroup(await endpoints.group(groupId));
        if (result.completed_now) celebrateCompletion(result.book.title);
        else toast("Progresso atualizado.");
        break;
      }
      case "cycle-review": {
        const groupId = state.currentGroup.id;
        await endpoints.saveCycleReview(groupId, Number(form.dataset.cycleId), {
          rating: Number(data.get("rating")), review_text: String(data.get("review_text") || ""),
        });
        if (route().name === "group" && route().id === groupId) showUpdatedGroup(await endpoints.group(groupId));
        toast("Avaliação salva.");
        break;
      }
      case "chat-message": {
        const groupId = state.currentGroup?.id;
        const content = String(data.get("content") || "").trim();
        if (!groupId || !content || state.groupTab !== "chat") break;
        const message = await endpoints.postGroupMessage(groupId, content);
        if (isGroupTab(groupId, "chat")) {
          mergeChatMessages([message]);
          state.groupMessagesLoading = false;
          if (form.isConnected) {
            if (String(form.elements.content.value).trim() === content) form.reset();
            form.querySelector("textarea")?.focus();
          }
          paintChatMessages();
          loadChatMessages(groupId);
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
        [state.books] = await Promise.all([endpoints.books(), loadPersonalBooks()]);
        renderExternalResults();
        const details = [
          `${result.marked_read} livro(s) importado(s) do Skoob.`,
          result.already_read ? `${result.already_read} já no histórico.` : "",
          result.skipped ? `${result.skipped} sem número de páginas.` : "",
        ];
        toast(details.filter(Boolean).join(" "));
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
    if (form.dataset.form === "chat-message") {
      delete form.dataset.sending;
      if (submit?.isConnected) submit.disabled = chatPermissions(state.currentGroup).disabled;
    } else if (submit?.isConnected) submit.disabled = false;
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

