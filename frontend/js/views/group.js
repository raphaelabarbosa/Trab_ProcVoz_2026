import { bookCover, escapeHtml, initials, themeModeLabel } from "../ui.js";

function progressList(cycle) {
  return cycle.progress.map((item) => `
    <div class="progress-row">
      <span>${escapeHtml(item.name)}</span>
      <div class="progress-track"><div class="progress-fill" style="width:${item.percentage}%"></div></div>
      <strong>${item.percentage}%</strong>
    </div>`).join("");
}

function currentBook(group, userId) {
  const cycle = group.current_cycle;
  if (!cycle) return `<div class="empty"><h3>Nenhum livro definido</h3><p>O host ainda precisa calcular a leitura do próximo ciclo.</p></div>`;
  const mine = cycle.progress.find((item) => item.user_id === userId);
  return `
    <div class="card">
      <div class="book-card">
        ${bookCover(cycle.book)}
        <div>
          <div class="badges"><span class="badge">${escapeHtml(cycle.cycle_key)}</span>${cycle.theme ? `<span class="badge accent">${escapeHtml(cycle.theme.name)}</span>` : ""}${cycle.reread_required ? `<span class="badge accent">Releitura</span>` : ""}</div>
          <h2>${escapeHtml(cycle.book.title)}</h2>
          <p class="muted">${escapeHtml(cycle.book.author)} • ${cycle.book.page_count} páginas</p>
          <p class="small muted">${escapeHtml(cycle.selection_reason)}</p>
        </div>
      </div>
      <div class="section">
        <h3>Progresso do clube</h3>
        ${progressList(cycle)}
      </div>
      <form class="toolbar" data-form="progress">
        <input class="input" name="current_page" type="number" min="0" max="${cycle.book.page_count}" value="${mine?.current_page ?? 0}" aria-label="Página atual" />
        <span class="small muted">de ${cycle.book.page_count} páginas</span>
        <button class="btn btn-secondary" type="submit">Atualizar meu progresso</button>
      </form>
    </div>`;
}

function selectionArea(group, preview) {
  if (group.my_role !== "host") return "";
  if (group.current_cycle) {
    return `
      <section class="card">
        <div class="eyebrow">Ferramenta do host</div>
        <h3>Livro deste ciclo definido</h3>
        <p class="muted small">O livro do mês atual já foi escolhido. Uma nova escolha ficará disponível no próximo ciclo.</p>
      </section>`;
  }
  return `
    <section class="card">
      <div class="eyebrow">Ferramenta do host</div>
      <h3>Definir próximo livro</h3>
      <p class="muted small">Primeiro veja quais livros permanecem depois de cruzar o catálogo com o histórico de todos os membros. Depois você pode escolher um deles ou deixar o sistema sortear.</p>
      ${preview ? `
        <div class="notice ${preview.reread_required ? "" : "success-notice"}">
          <strong>${preview.reread_required ? "Releitura necessária" : `${preview.unread_total} livro(s) novo(s) disponível(is)`}</strong><br />
          ${escapeHtml(preview.reason)}
        </div>
        ${preview.theme ? `<p class="small"><strong>Tema deste cálculo:</strong> ${escapeHtml(preview.theme.name)}</p>` : `<p class="small"><strong>Tema deste cálculo:</strong> livre</p>`}
        <p class="small"><strong>Catálogo elegível:</strong> ${preview.eligible_total} • <strong>Após histórico:</strong> ${preview.unread_total}</p>
        ${preview.candidates.length ? `
          <div class="candidate-books">${preview.candidates.slice(0, 5).map((book) => `<div class="candidate-book">${bookCover(book, false, true)}<span>${escapeHtml(book.title)}</span></div>`).join("")}</div>
          <form class="manual-book-form" data-form="manual-cycle">
            <div class="field">
              <label for="manual-cycle-book">Escolher livro manualmente</label>
              <select class="select" id="manual-cycle-book" name="book_id" required>
                <option value="">Selecione um livro elegível…</option>
                ${preview.candidates.map((book) => `<option value="${book.id}">${escapeHtml(book.title)} — ${escapeHtml(book.author)}</option>`).join("")}
              </select>
            </div>
            <button class="btn btn-primary" type="submit">Definir livro escolhido</button>
          </form>` : ""}
      ` : ""}
      <div class="card-actions">
        <button class="btn btn-ghost" data-action="preview-selection">${preview ? "Recalcular prévia" : "Ver prévia do cálculo"}</button>
        ${preview && !preview.no_catalog_books ? `<button class="btn btn-secondary" data-action="select-cycle">Sortear automaticamente</button>` : ""}
      </div>
    </section>`;
}

export function groupView({ group, user, preview }) {
  return `
    <div class="topbar">
      <div>
        <button class="link-button" data-nav="#/clubs">← Voltar aos clubes</button>
        <div class="badges" style="margin-top:14px"><span class="badge">${group.visibility === "public" ? "Público" : "Privado"}</span><span class="badge accent">${escapeHtml(themeModeLabel(group.theme_mode))}</span></div>
        <h2>${escapeHtml(group.name)}</h2>
        <p class="muted">${escapeHtml(group.description || "Clube de leitura")}</p>
      </div>
      ${group.invite_code ? `<div class="card"><span class="small muted">Código de convite</span><br /><strong>${escapeHtml(group.invite_code)}</strong></div>` : ""}
    </div>

    <div class="split">
      <div>
        <section>
          <div class="section-head"><div><div class="eyebrow">Ciclo atual</div><h2>Livro do mês</h2></div></div>
          ${currentBook(group, user.id)}
        </section>
        <section class="section">${selectionArea(group, preview)}</section>
        <section class="section">
          <div class="section-head"><div><div class="eyebrow">Arquivo do clube</div><h2>Histórico</h2></div></div>
          ${group.history.length ? `<div class="grid">${group.history.map((cycle) => `<article class="card history-book-card">${bookCover(cycle.book, false, true)}<div><span class="badge">${escapeHtml(cycle.cycle_key)}</span><h3 style="margin-top:12px">${escapeHtml(cycle.book.title)}</h3><p class="muted small">${escapeHtml(cycle.book.author)} • ${cycle.book.page_count} páginas</p></div></article>`).join("")}</div>` : `<div class="empty">O histórico aparecerá depois do primeiro ciclo.</div>`}
        </section>
      </div>
      <aside class="card">
        <div class="eyebrow">Comunidade</div>
        <h3>${group.members.length} membro(s)</h3>
        <div class="member-list">
          ${group.members.map((member) => `<div class="member"><div class="member-info"><span class="avatar">${initials(member.name)}</span><div><strong>${escapeHtml(member.name)}</strong><div class="small muted">${member.role === "host" ? "Host" : "Membro"}</div></div></div>${member.id === user.id ? `<span class="badge">Você</span>` : ""}</div>`).join("")}
        </div>
        <div class="section small muted">Modo do clube: <strong>${escapeHtml(themeModeLabel(group.theme_mode))}</strong>${group.fixed_theme ? `<br />Tema: <strong>${escapeHtml(group.fixed_theme.name)}</strong>` : ""}</div>
      </aside>
    </div>`;
}

