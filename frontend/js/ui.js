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

let modalReturnFocus = null;
let previousBodyOverflow = "";

function handleModalKeydown(event) {
  const dialog = document.querySelector("#modal-root [role='dialog']");
  if (!dialog) return;

  if (event.key === "Escape") {
    event.preventDefault();
    closeModal();
    return;
  }
  if (event.key !== "Tab") return;

  const focusable = [...dialog.querySelectorAll("button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), a[href], [tabindex]:not([tabindex='-1'])")]
    .filter((element) => element.getClientRects().length && !element.closest("[hidden]"));
  if (!focusable.length) {
    event.preventDefault();
    dialog.focus();
    return;
  }

  const first = focusable[0];
  const last = focusable[focusable.length - 1];
  if (event.shiftKey && (document.activeElement === first || !dialog.contains(document.activeElement))) {
    event.preventDefault();
    last.focus();
  } else if (!event.shiftKey && (document.activeElement === last || !dialog.contains(document.activeElement))) {
    event.preventDefault();
    first.focus();
  }
}

export function toast(message, type = "ok") {
  const root = document.querySelector("#toast-root");
  if (!root) return;
  const el = document.createElement("div");
  el.className = `toast ${type === "error" ? "error" : ""}`;
  el.setAttribute("role", type === "error" ? "alert" : "status");
  el.textContent = message;
  root.append(el);
  setTimeout(() => el.remove(), 3400);
}

export function modal(content) {
  const root = document.querySelector("#modal-root");
  if (!root) return;
  if (!root.querySelector("[role='dialog']")) {
    modalReturnFocus = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    previousBodyOverflow = document.body.style.overflow;
  }
  root.innerHTML = `<div class="modal-backdrop" data-modal-backdrop><div class="modal" role="dialog" aria-modal="true" aria-label="Janela do BookClub" tabindex="-1">${content}</div></div>`;
  const dialog = root.querySelector(".modal");
  const heading = dialog.querySelector(".modal-head h2, .completion h2");
  if (heading) {
    heading.id = "bookclub-modal-title";
    dialog.setAttribute("aria-labelledby", heading.id);
    dialog.removeAttribute("aria-label");
  }
  document.body.style.overflow = "hidden";
  document.removeEventListener("keydown", handleModalKeydown);
  document.addEventListener("keydown", handleModalKeydown);
  root.querySelector("[data-modal-backdrop]").addEventListener("click", (event) => {
    if (event.target === event.currentTarget) closeModal();
  });
  (dialog.querySelector("[autofocus], input:not([disabled]), button:not([disabled])") || dialog).focus();
}

export function celebrateCompletion(title) {
  modal(`<div class="completion" role="status">
    <div class="completion-confetti" aria-hidden="true">${Array.from({ length: 24 }, (_, i) => `<span style="--i:${i}"></span>`).join("")}</div>
    <div class="completion-mark" aria-hidden="true">✓</div>
    <h2>Você terminou este livro!</h2>
    <p><strong>${escapeHtml(title)}</strong> foi adicionado ao seu histórico de livros lidos.</p>
    <button class="btn btn-primary" data-action="close-modal" autofocus>Continuar</button>
  </div>`);
  document.querySelector(".completion button")?.focus();
}

export function closeModal() {
  const root = document.querySelector("#modal-root");
  if (root) root.innerHTML = "";
  document.removeEventListener("keydown", handleModalKeydown);
  document.body.style.overflow = previousBodyOverflow;
  if (modalReturnFocus?.isConnected) modalReturnFocus.focus({ preventScroll: true });
  modalReturnFocus = null;
}

export function loading() {
  return `<div class="loading" role="status"><div><div class="spinner" aria-hidden="true"></div><p class="small muted">Carregando…</p></div></div>`;
}

export function themeModeLabel(mode) {
  return ({ free: "Tema livre", fixed: "Tema fixo", rotating_match: "Preferências do clube" })[mode] || mode;
}

export function progressBar(percentage, label = "Progresso") {
  const amount = Math.max(0, Math.min(100, Number(percentage) || 0));
  return `<div class="progress-track" role="progressbar" aria-label="${escapeHtml(label)}" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${amount}"><div class="progress-fill" style="width:${amount}%"></div></div>`;
}

export function shell({ user, active = "home", content }) {
  const nav = [
    ["home", "Início", "Início", "⌂", "#/"],
    ["groups", "Meus clubes", "Clubes", "▣", "#/clubs"],
    ["explore", "Explorar livros", "Livros", "▤", "#/explore"],
    ["profile", "Meu perfil", "Perfil", "◉", "#/profile"],
    ["help", "Glossário", "Glossário", "?", "#/help"],
  ];
  return `
    <div class="shell">
      <a href="#main-content" class="skip-link">Ir para o conteúdo</a>
      <header class="site-header">
        <div class="site-header-inner">
          <a class="brand" href="#/" aria-label="BookClub - início">
            <span class="brand-icon" aria-hidden="true">b<span class="brand-dot">.</span></span><span class="brand-text">bookclub<span class="brand-dot">.</span></span>
          </a>
          <nav class="nav" aria-label="Navegação principal">
            ${nav.map(([key, label, mobileLabel, icon, href]) => `<a href="${href}" class="${active === key ? "active" : ""}" ${active === key ? 'aria-current="page"' : ""}><span class="nav-icon" aria-hidden="true">${icon}</span><span class="nav-label">${label}</span><span class="nav-mobile-label">${mobileLabel}</span></a>`).join("")}
          </nav>
          <div class="header-actions">
            <div class="user-mini"><strong>${escapeHtml(user.name)}</strong><span>${escapeHtml(user.email)}</span></div><span class="avatar header-avatar" aria-hidden="true">${escapeHtml(initials(user.name))}</span>
            <button class="btn btn-ghost btn-compact header-logout" data-action="logout">Sair</button>
          </div>
        </div>
      </header>
      <main class="main" id="main-content" tabindex="-1">${content}</main>
      <footer class="site-footer"><span>bookclub<span class="brand-dot">.</span></span>${active === "help" ? "" : '<a class="footer-help" href="#/help">Glossário</a>'}<span>Mais histórias. Mais encontros.</span></footer>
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

