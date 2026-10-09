export function escapeHtml(value = "") {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

export function initials(name = "?") {
  return name.split(/\s+/).filter(Boolean).slice(0, 2).map((part) => part[0]).join("").toUpperCase();
}

export function toast(message, type = "ok") {
  const root = document.querySelector("#toast-root");
  if (!root) return;
  const el = document.createElement("div");
  el.className = `toast ${type === "error" ? "error" : ""}`;
  el.textContent = message;
  root.append(el);
  setTimeout(() => el.remove(), 3400);
}

export function modal(content) {
  const root = document.querySelector("#modal-root");
  root.innerHTML = `<div class="modal-backdrop" data-modal-backdrop><div class="modal">${content}</div></div>`;
  root.querySelector("[data-modal-backdrop]").addEventListener("click", (event) => {
    if (event.target === event.currentTarget) closeModal();
  });
}

export function closeModal() {
  const root = document.querySelector("#modal-root");
  if (root) root.innerHTML = "";
}

export function loading() {
  return `<div class="loading"><div><div class="spinner"></div><p class="small muted">Carregando…</p></div></div>`;
}

export function themeModeLabel(mode) {
  return ({ free: "Tema livre", fixed: "Tema fixo", rotating_match: "Preferências do clube" })[mode] || mode;
}

export function shell({ user, active = "home", content }) {
  const nav = [
    ["home", "⌂", "Início", "#/"],
    ["groups", "▤", "Clubes", "#/clubs"],
    ["profile", "◉", "Meu perfil", "#/profile"],
  ];
  return `
    <div class="shell">
      <aside class="sidebar">
        <a class="brand" href="#/" style="text-decoration:none;color:inherit">
          <span class="brand-mark">B</span><span class="brand-text">BookClub</span>
        </a>
        <nav class="nav">
          ${nav.map(([key, icon, label, href]) => `<button class="${active === key ? "active" : ""}" data-nav="${href}">${icon} &nbsp;${label}</button>`).join("")}
        </nav>
        <div class="sidebar-footer">
          <div class="user-mini"><strong>${escapeHtml(user.name)}</strong><span>${escapeHtml(user.email)}</span></div>
          <button class="btn btn-ghost" data-action="logout">Sair</button>
        </div>
      </aside>
      <main class="main">${content}</main>
    </div>`;
}

export function bookCover(book, accent = false, compact = false) {
  const title = typeof book === "string" ? book : book?.title || "Livro";
  const coverUrl = typeof book === "object" ? book?.cover_url : null;
  const classes = `book-cover-frame ${compact ? "compact" : ""}`;
  const fallback = `<div class="book-cover ${accent ? "accent" : ""}" ${coverUrl ? "hidden" : ""}>${escapeHtml(title)}</div>`;
  if (!coverUrl) return `<div class="${classes}">${fallback}</div>`;
  return `<div class="${classes}"><img class="book-cover-image" data-book-cover src="${escapeHtml(coverUrl)}" alt="Capa de ${escapeHtml(title)}" loading="lazy" />${fallback}</div>`;
}

