const TOKEN_KEY = "bookclub_token";

// Tokens antigos eram persistidos entre visitas. Removemos esse legado para
// que uma nova sessão do navegador sempre comece pela tela de login.
localStorage.removeItem(TOKEN_KEY);

export const session = {
  get token() { return sessionStorage.getItem(TOKEN_KEY); },
  set token(value) {
    if (value) sessionStorage.setItem(TOKEN_KEY, value);
    else sessionStorage.removeItem(TOKEN_KEY);
  },
  clear() { sessionStorage.removeItem(TOKEN_KEY); },
};

export async function api(path, options = {}) {
  const headers = new Headers(options.headers || {});
  if (options.body && !headers.has("Content-Type")) headers.set("Content-Type", "application/json");
  if (session.token) headers.set("Authorization", `Bearer ${session.token}`);

  const response = await fetch(path, { ...options, headers });
  if (response.status === 204) return null;

  const contentType = response.headers.get("content-type") || "";
  const data = contentType.includes("application/json") ? await response.json() : await response.text();
  if (!response.ok) {
    if (response.status === 401) {
      session.clear();
      window.dispatchEvent(new CustomEvent("bookclub:auth-expired"));
    }
    const message = data?.detail || data?.message || `Erro ${response.status}`;
    throw new Error(Array.isArray(message) ? message.map((x) => x.msg).join(", ") : message);
  }
  return data;
}

export const endpoints = {
  themes: () => api("/api/books/themes"),
  books: (params = {}) => {
    const qs = new URLSearchParams(Object.entries(params).filter(([, value]) => value !== "" && value != null));
    return api(`/api/books${qs.size ? `?${qs}` : ""}`);
  },
  searchExternalBooks: (query, limit = 18) => api(`/api/books/external/search?q=${encodeURIComponent(query)}&limit=${limit}`),
  importExternalBook: (book) => api("/api/books/external/import", { method: "POST", body: JSON.stringify(book) }),
  login: (payload) => api("/api/auth/login", { method: "POST", body: JSON.stringify(payload) }),
  register: (payload) => api("/api/auth/register", { method: "POST", body: JSON.stringify(payload) }),
  logout: () => api("/api/auth/logout", { method: "POST" }),
  me: () => api("/api/users/me"),
  updateProfile: (payload) => api("/api/users/me/profile", { method: "PUT", body: JSON.stringify(payload) }),
  readBooks: (themeId = "") => api(`/api/users/me/read-books${themeId ? `?theme_id=${themeId}` : ""}`),
  cycleReviews: () => api("/api/users/me/cycle-reviews"),
  importSkoobPublic: (username) => api("/api/users/me/read-books/import-skoob-public", { method: "POST", body: JSON.stringify({ username }) }),
  importSkoobSession: (token) => api("/api/users/me/read-books/import-skoob", { method: "POST", body: JSON.stringify({ token }) }),
  addReadBook: (bookId) => api(`/api/users/me/read-books/${bookId}`, { method: "POST" }),
  removeReadBook: (bookId) => api(`/api/users/me/read-books/${bookId}`, { method: "DELETE" }),
  wishlist: () => api("/api/users/me/wishlist"),
  saveWishBook: (bookId) => api(`/api/users/me/wishlist/${bookId}`, { method: "PUT" }),
  removeWishBook: (bookId) => api(`/api/users/me/wishlist/${bookId}`, { method: "DELETE" }),
  groups: () => api("/api/groups"),
  createGroup: (payload) => api("/api/groups", { method: "POST", body: JSON.stringify(payload) }),
  joinByCode: (inviteCode) => api("/api/groups/join", { method: "POST", body: JSON.stringify({ invite_code: inviteCode }) }),
  joinGroup: (groupId, inviteCode = null) => api(`/api/groups/${groupId}/join`, { method: "POST", body: JSON.stringify({ invite_code: inviteCode }) }),
  group: (groupId) => api(`/api/groups/${groupId}`),
  groupMemberProfile: (groupId, memberId) => api(`/api/groups/${groupId}/members/${memberId}/profile`),
  updateFixedThemes: (groupId, fixedThemeIds) => api(`/api/groups/${groupId}/fixed-themes`, { method: "PUT", body: JSON.stringify({ fixed_theme_ids: fixedThemeIds }) }),
  groupMessages: (groupId, afterId = 0) => api(`/api/groups/${groupId}/messages?after_id=${afterId}`),
  olderGroupMessages: (groupId, beforeId) => api(`/api/groups/${groupId}/messages?before_id=${beforeId}`),
  postGroupMessage: (groupId, content) => api(`/api/groups/${groupId}/messages`, { method: "POST", body: JSON.stringify({ content }) }),
  groupPolls: (groupId, messageIds = []) => {
    const query = new URLSearchParams(messageIds.map((id) => ["message_ids", id]));
    return api(`/api/groups/${groupId}/polls${query.toString() ? `?${query}` : ""}`);
  },
  createGroupPoll: (groupId, payload) => api(`/api/groups/${groupId}/polls`, { method: "POST", body: JSON.stringify(payload) }),
  voteGroupPoll: (groupId, pollId, optionIds) => api(`/api/groups/${groupId}/polls/${pollId}/vote`, { method: "PUT", body: JSON.stringify({ option_ids: optionIds }) }),
  groupEvents: (groupId) => api(`/api/groups/${groupId}/events`),
  upcomingEvents: () => api("/api/groups/events/upcoming"),
  createGroupEvent: (groupId, payload) => api(`/api/groups/${groupId}/events`, { method: "POST", body: JSON.stringify(payload) }),
  updateGroupEvent: (groupId, eventId, payload) => api(`/api/groups/${groupId}/events/${eventId}`, { method: "PUT", body: JSON.stringify(payload) }),
  cancelGroupEvent: (groupId, eventId) => api(`/api/groups/${groupId}/events/${eventId}/cancel`, { method: "POST" }),
  respondGroupEvent: (groupId, eventId, response) => api(`/api/groups/${groupId}/events/${eventId}/response`, { method: "PUT", body: JSON.stringify({ response }) }),
  setGroupChatEnabled: (groupId, enabled) => api(`/api/groups/${groupId}/chat`, { method: "PUT", body: JSON.stringify({ enabled }) }),
  setMemberChatMuted: (groupId, memberId, muted) => api(`/api/groups/${groupId}/members/${memberId}/chat-mute`, { method: "PUT", body: JSON.stringify({ muted }) }),
  deleteGroup: (groupId) => api(`/api/groups/${groupId}`, { method: "DELETE" }),
  removeMember: (groupId, memberId) => api(`/api/groups/${groupId}/members/${memberId}`, { method: "DELETE" }),
  previewSelection: (groupId) => api(`/api/groups/${groupId}/selection-preview`),
  selectCycle: (groupId, cycleKey = null, bookId = null, expectedCycleId = null) => api(`/api/groups/${groupId}/cycles`, { method: "POST", body: JSON.stringify({ cycle_key: cycleKey, book_id: bookId, expected_cycle_id: expectedCycleId }) }),
  closeCycle: (groupId, cycleId) => api(`/api/groups/${groupId}/cycles/${cycleId}/close`, { method: "POST" }),
  saveCycleReview: (groupId, cycleId, payload) => api(`/api/groups/${groupId}/cycles/${cycleId}/review`, { method: "PUT", body: JSON.stringify(payload) }),
  updateProgress: (groupId, currentPage, cycleId = null) => api(`/api/groups/${groupId}/progress`, { method: "PUT", body: JSON.stringify({ current_page: Number(currentPage), cycle_id: cycleId }) }),
};

