import { bookCover, escapeHtml, initials, progressBar, themeModeLabel } from "../ui.js?v=20261111.1";

function formatDate(value) {
  if (!value) return "";
  const [year, month, day] = String(value).slice(0, 10).split("-");
  return year && month && day ? `${day}/${month}/${year}` : "";
}

function progressList(cycle) {
  return cycle.progress.map((item) => `
    <div class="progress-row">
      <span>${escapeHtml(item.name)}</span>
      ${progressBar(item.percentage, `Progresso de ${item.name}`)}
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
          <div class="badges">${cycle.theme ? `<span class="badge accent">${escapeHtml(cycle.theme.name)}</span>` : ""}${cycle.reread_required ? `<span class="badge accent">Releitura</span>` : ""}</div>
          <h2>${escapeHtml(cycle.book.title)}</h2>
          <p class="muted">${escapeHtml(cycle.book.author)} • ${cycle.book.page_count} páginas</p>
          <p class="small muted">${escapeHtml(cycle.selection_reason)}</p>
        </div>
      </div>
      <div class="section">
        <h3>Progresso do clube</h3>
        ${progressList(cycle)}
      </div>
      ${cycle.is_closed ? `<p class="notice">Leitura encerrada pelo host. O progresso registrado até o encerramento foi preservado.</p>` : `<form class="toolbar" data-form="progress">
        <input class="input" name="current_page" type="number" min="0" max="${cycle.book.page_count}" value="${mine?.current_page ?? 0}" aria-label="Página atual" />
        <span class="small muted">de ${cycle.book.page_count} páginas</span>
        <button class="btn btn-secondary" type="submit">Atualizar meu progresso</button>
      </form>`}
    </div>`;
}

function selectionArea(group, preview, drawnBook) {
  if (group.my_role !== "host") return "";
  if (group.current_cycle && !group.current_cycle.all_finished && !group.current_cycle.is_closed) {
    return `
      <section class="card selection-card">
        <div class="eyebrow">Ferramenta do host</div>
        <h3>Livro deste ciclo definido</h3>
        <p class="muted small">Você pode aguardar todos terminarem ou encerrar esta leitura agora. O progresso já registrado será preservado e quem ainda não concluiu não terá o livro marcado como lido.</p>
        <div class="card-actions"><button class="btn btn-danger" data-action="close-cycle">Encerrar leitura</button></div>
      </section>`;
  }
  return `
    <section class="card selection-card">
      <div class="eyebrow">Ferramenta do host</div>
      <h3>Definir próximo livro</h3>
      ${group.current_cycle?.all_finished ? `<p class="notice success-notice">Todos terminaram! O clube já pode começar uma nova leitura.</p>` : ""}
      ${group.current_cycle?.is_closed && !group.current_cycle?.all_finished ? `<p class="notice success-notice">A leitura anterior foi encerrada pelo host. O clube já pode escolher o próximo livro.</p>` : ""}
      <p class="muted small">Veja os livros elegíveis e sorteie uma sugestão. Você pode sortear novamente: o livro do mês só será salvo ao confirmar sua escolha.</p>
      ${preview ? `
        ${preview.no_catalog_books ? `<p class="notice">Não encontramos livros disponíveis para este ciclo.</p>` : ""}
        <div class="notice ${preview.reread_required ? "" : "success-notice"}">
          <strong>${preview.reread_required ? "Releitura necessária" : `${preview.unread_total} livro(s) novo(s) disponível(is)`}</strong><br />
          ${escapeHtml(preview.reason)}
        </div>
        ${preview.theme ? `<p class="small"><strong>Tema deste cálculo:</strong> ${escapeHtml(preview.theme.name)}</p>` : `<p class="small"><strong>Tema deste cálculo:</strong> livre</p>`}
        <p class="small"><strong>Livros elegíveis:</strong> ${preview.eligible_total} • <strong>Após histórico:</strong> ${preview.unread_total}</p>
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
      ${drawnBook ? `<div class="draw-suggestion" role="status">
        <div class="eyebrow">Sugestão sorteada</div>
        <div class="book-card">${bookCover(drawnBook)}<div>
          <h3>${escapeHtml(drawnBook.title)}</h3>
          <p class="muted">${escapeHtml(drawnBook.author)} • ${drawnBook.page_count} páginas</p>
          <p class="small muted">Ainda não confirmado. Sorteie outro ou confirme para iniciar a leitura do mês.</p>
        </div></div>
      </div>` : ""}
      <div class="card-actions">
        <button class="btn btn-secondary" data-action="select-cycle">${drawnBook ? "Sortear outro" : "Sortear livro"}</button>
        ${drawnBook ? `<button class="btn btn-primary" data-action="confirm-draw">Confirmar livro do mês</button>` : ""}
      </div>
    </section>`;
}

function rankingView(group) {
  const cycle = group.current_cycle;
  if (!cycle) return `<div class="empty"><h3>Ranking ainda indisponível</h3><p>O ranking aparece quando o clube inicia uma leitura.</p></div>`;
  const ranking = [...cycle.progress].sort((a, b) =>
    b.current_page - a.current_page ||
    String(a.updated_at || "").localeCompare(String(b.updated_at || "")) ||
    a.name.localeCompare(b.name)
  );
  return `<section class="card ranking-card">
    <div class="section-head"><div><div class="eyebrow">Leitura atual</div><h2>Ranking de progresso</h2></div></div>
    <p class="muted small">Ordenado por páginas lidas. Em caso de empate, aparece primeiro quem chegou àquela quantidade antes.</p>
    <div class="ranking-list">
      ${ranking.map((item, index) => {
        const completed = item.current_page >= cycle.book.page_count;
        return `<div class="ranking-row">
          <div class="ranking-position">${index + 1}</div>
          <div class="ranking-main">
            <div class="ranking-head"><strong>${escapeHtml(item.name)}</strong>${completed ? `<span class="ranking-complete" title="Leitura concluída">✓ Concluído</span>` : ""}</div>
            <div class="ranking-progress">${progressBar(item.percentage, `Progresso de ${item.name}`)}<strong>${item.percentage}%</strong></div>
            <div class="small muted">${item.current_page} de ${cycle.book.page_count} páginas</div>
          </div>
        </div>`;
      }).join("")}
    </div>
  </section>`;
}

function historyView(group) {
  return `<section class="section"><div class="section-head"><div><div class="eyebrow">Arquivo do clube</div><h2>Histórico de leituras</h2></div></div>${group.history.length ? `<div class="grid">${group.history.map((cycle) => `<article class="card history-book-card">${bookCover(cycle.book, false, true)}<div><h3>${escapeHtml(cycle.book.title)}</h3><p class="muted small">${escapeHtml(cycle.book.author)} · ${cycle.book.page_count} páginas</p><p class="small"><strong>Início:</strong> ${escapeHtml(formatDate(cycle.created_at))}${cycle.is_closed ? " · ciclo encerrado" : ""}</p></div></article>`).join("")}</div>` : `<div class="empty">O histórico aparecerá depois do primeiro ciclo.</div>`}</section>`;
}

function membersView(group, user) {
  return `<section class="card"><div class="section-head"><div><div class="eyebrow">Comunidade</div><h2>${group.members.length} membro(s)</h2></div></div><div class="member-list">${group.members.map((member) => `<div class="member"><div class="member-info"><span class="avatar">${escapeHtml(initials(member.name))}</span><div><strong>${escapeHtml(member.name)}</strong><div class="small muted">${member.role === "host" ? "Organizador" : "Membro"}</div></div></div>${member.id === user.id ? `<span class="badge">Você</span>` : group.my_role === "host" && member.role !== "host" ? `<button class="btn btn-danger btn-compact" data-remove-member="${member.id}" aria-label="Remover ${escapeHtml(member.name)} do clube">Remover</button>` : ""}</div>`).join("")}</div></section>`;
}

export function chatMessagesView(messages, userId, loading = false) {
  if (loading) return '<p class="muted small" role="status">Carregando conversa…</p>';
  if (!messages.length) return '<div class="empty"><h3>Comece a conversa</h3><p>Compartilhe ideias, perguntas e impressões sobre a leitura com o clube.</p></div>';
  return messages.map((message) => `<article class="chat-message ${message.user_id === userId ? "chat-message-own" : ""}">
    <div class="chat-message-meta"><strong>${escapeHtml(message.author)}</strong><time datetime="${escapeHtml(message.created_at)}">${escapeHtml(String(message.created_at).replace("T", " ").slice(0, 16))}</time></div>
    <p>${escapeHtml(message.content)}</p>
  </article>`).join("");
}

function chatView(group, user, messages, loading) {
  return `<section class="card club-chat"><div class="section-head"><div><div class="eyebrow">Conversa do clube</div><h2>Chat</h2><p class="muted small">As mensagens ficam disponíveis para os membros deste clube.</p></div></div>
    <div class="chat-messages" role="log" aria-label="Mensagens do clube" aria-live="polite" aria-relevant="additions" data-chat-messages>${chatMessagesView(messages, user.id, loading)}</div>
    <p class="small muted" data-chat-status role="status"></p>
    <form data-form="chat-message" class="chat-form"><label for="chat-content">Sua mensagem</label><textarea class="textarea" id="chat-content" name="content" rows="2" maxlength="1000" required placeholder="O que achou do livro até agora?"></textarea><button type="submit" class="btn btn-primary">Enviar</button></form>
  </section>`;
}

export function groupView({ group, user, preview, drawnBook = null, activeTab = "overview", messages = [], messagesLoading = false }) {
  const tabs = [["overview", "Visão geral"], ["chat", "Chat"], ["ranking", "Ranking"], ["history", "Histórico"], ["members", "Membros"], ...(group.my_role === "host" ? [["admin", "Organização"]] : [])];
  const content = activeTab === "ranking" ? rankingView(group)
    : activeTab === "chat" ? chatView(group, user, messages, messagesLoading)
    : activeTab === "history" ? historyView(group)
      : activeTab === "members" ? membersView(group, user)
        : activeTab === "admin" ? `<div class="section">${selectionArea(group, preview, drawnBook)}<section class="card"><div class="eyebrow">Configuração do clube</div><h3>Organização</h3><p class="muted small">Modo do clube: <strong>${escapeHtml(themeModeLabel(group.theme_mode))}</strong>${group.fixed_theme ? `<br />Tema: <strong>${escapeHtml(group.fixed_theme.name)}</strong>` : ""}</p>${group.invite_code ? `<p class="notice"><strong>Código de convite:</strong> ${escapeHtml(group.invite_code)}</p>` : ""}<button class="btn btn-danger" data-action="delete-group">Excluir clube</button></section></div>`
          : `<section><div class="section-head"><div><div class="eyebrow">Ciclo atual</div><h2>Livro do mês</h2></div></div>${currentBook(group, user.id)}</section>${group.my_role === "host" ? `<section class="section">${selectionArea(group, preview, drawnBook)}</section>` : ""}${historyView(group)}`;
  return `<div class="page-enter"><section class="group-intro"><button class="link-button" data-nav="#/clubs">← Todos os clubes</button><div class="group-meta" style="margin-top:22px"><span class="badge">${group.visibility === "public" ? "Público" : "Privado"}</span>${group.theme_mode ? `<span class="badge accent">${escapeHtml(themeModeLabel(group.theme_mode))}</span>` : ""}<span class="badge">${group.members.length} ${group.members.length === 1 ? "participante" : "participantes"}</span></div><div class="eyebrow">Um espaço para compartilhar histórias</div><h2>${escapeHtml(group.name)}</h2><p class="muted">${escapeHtml(group.description || "Um clube para quem ama ler junto.")}</p></section><div class="club-tabs" role="tablist" aria-label="Áreas do clube">${tabs.map(([id, label]) => `<button class="club-tab ${activeTab === id ? "active" : ""}" type="button" data-group-tab="${id}" id="club-tab-${id}" role="tab" aria-controls="club-panel" aria-selected="${activeTab === id}" tabindex="${activeTab === id ? 0 : -1}">${label}</button>`).join("")}</div><div class="${activeTab === "overview" ? "split" : ""}"><div id="club-panel" role="tabpanel" aria-labelledby="club-tab-${activeTab}" tabindex="0">${content}</div>${activeTab === "overview" ? `<aside class="card"><div class="eyebrow">Quem lê com você</div><h3>${group.members.length} ${group.members.length === 1 ? "pessoa" : "pessoas"}</h3><div class="member-list">${group.members.slice(0, 5).map((member) => `<div class="member"><div class="member-info"><span class="avatar">${escapeHtml(initials(member.name))}</span><div><strong>${escapeHtml(member.name)}</strong><div class="small muted">${member.role === "host" ? "Organizador" : "Membro"}</div></div></div>${member.id === user.id ? `<span class="badge">Você</span>` : group.my_role === "host" && member.role !== "host" ? `<button class="btn btn-danger btn-compact" data-remove-member="${member.id}" aria-label="Remover ${escapeHtml(member.name)} do clube">Remover</button>` : ""}</div>`).join("")}</div><button class="link-button" data-group-tab="members">Ver todas as pessoas ↗</button>${group.my_role === "host" ? `<div class="card-actions"><button class="btn btn-danger btn-compact" data-action="delete-group">Excluir clube</button></div>` : ""}</aside>` : ""}</div></div>`;
}

export function administrationModal(group, member = null) {
  const removing = Boolean(member);
  return `<div class="modal-head"><h2>${removing ? "Remover membro?" : "Excluir clube?"}</h2></div>
    <p>${removing ? `Deseja remover <strong>${escapeHtml(member.name)}</strong> do clube <strong>${escapeHtml(group.name)}</strong>? Essa pessoa perderá o acesso ao clube.` : `Deseja excluir <strong>${escapeHtml(group.name)}</strong>? Todos os ciclos e progressos deste clube serão apagados. Essa ação não pode ser desfeita.`}</p>
    <p class="muted small">As contas e os históricos pessoais de livros lidos serão preservados.</p>
    <form data-form="${removing ? "remove-member" : "delete-group"}" data-group-id="${group.id}" ${removing ? `data-member-id="${member.id}"` : ""}>
      <div class="card-actions">
        <button class="btn btn-ghost" type="button" data-action="close-modal">Cancelar</button>
        <button class="btn btn-danger" type="submit">${removing ? "Remover membro" : "Excluir clube definitivamente"}</button>
      </div>
    </form>`;
}

