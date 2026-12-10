import { bookCover, escapeHtml, initials, progressBar, themeModeLabel } from "../ui.js?v=20261111.1";
import { fixedThemeFields } from "./group-themes.js?v=20261210.1";

function formatDate(value) {
  if (!value) return "";
  const [year, month, day] = String(value).slice(0, 10).split("-");
  return year && month && day ? `${day}/${month}/${year}` : "";
}

function memberProfileLink(userId, name) {
  return `<button type="button" class="member-profile-link" data-member-profile="${userId}" aria-haspopup="dialog">${escapeHtml(name)}</button>`;
}

export function memberProfileModal(profile, groupName) {
  const role = profile.role === "host" ? "Organizador" : "Membro";
  const themes = profile.themes.length
    ? `<div class="badges">${profile.themes.map((theme) => `<span class="badge accent">${escapeHtml(theme.name)}</span>`).join("")}</div>`
    : `<p class="muted small">Ainda não adicionou temas favoritos.</p>`;
  const readBooks = profile.read_books || [];
  return `<div class="modal-head"><div><div class="eyebrow">Perfil no clube</div><h2>${escapeHtml(profile.name)}</h2></div><button class="icon-button" type="button" data-action="close-modal" aria-label="Fechar janela">×</button></div>
    <p class="muted small">Participante de ${escapeHtml(groupName)} desde ${escapeHtml(formatDate(profile.joined_at))}</p>
    <div class="badges"><span class="badge">${role}</span></div>
    <section class="section"><div class="eyebrow">Temas favoritos</div>${themes}</section>
    <section class="section"><div class="eyebrow">Histórico de livros · ${readBooks.length}</div>${readBooks.length
      ? `<div class="member-history">${readBooks.map((book) => `<article class="history-book-card">${bookCover(book, false, true)}<div><h3>${escapeHtml(book.title)}</h3><p class="muted small">${escapeHtml(book.author)}${book.finished_at ? ` · lido em ${escapeHtml(formatDate(book.finished_at))}` : ""}</p>${book.themes?.length ? `<div class="badges">${book.themes.map((name) => `<span class="badge">${escapeHtml(name)}</span>`).join("")}</div>` : ""}</div></article>`).join("")}</div>`
      : `<p class="muted small">Ainda não adicionou livros ao histórico.</p>`}</section>`;
}

function progressList(cycle) {
  return cycle.progress.map((item) => `
    <div class="progress-row">
      ${memberProfileLink(item.user_id, item.name)}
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
      ${cycle.is_closed || mine?.completed_at ? `<p class="small">Você já pode avaliar esta leitura no <button type="button" class="link-button" data-group-tab="history">histórico do clube</button>.</p>` : ""}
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
        ${(preview.themes?.length || preview.theme) ? `<p class="small"><strong>Temas deste cálculo:</strong> ${(preview.themes?.length ? preview.themes : [preview.theme]).map((theme) => escapeHtml(theme.name)).join(", ")}</p>` : `<p class="small"><strong>Tema deste cálculo:</strong> livre</p>`}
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
            <div class="ranking-head">${memberProfileLink(item.user_id, item.name)}${completed ? `<span class="ranking-complete" title="Leitura concluída">✓ Concluído</span>` : ""}</div>
            <div class="ranking-progress">${progressBar(item.percentage, `Progresso de ${item.name}`)}<strong>${item.percentage}%</strong></div>
            <div class="small muted">${item.current_page} de ${cycle.book.page_count} páginas</div>
          </div>
        </div>`;
      }).join("")}
    </div>
  </section>`;
}

function historyView(group, userId) {
  return `<section class="section"><div class="section-head"><div><div class="eyebrow">Arquivo do clube</div><h2>Histórico de leituras</h2></div></div>${group.history.length ? `<div class="grid">${group.history.map((cycle) => {
    const reviews = cycle.reviews || [];
    const mine = reviews.find((review) => review.user_id === userId);
    const progress = (cycle.progress || []).find((item) => item.user_id === userId);
    const canReview = cycle.has_ended || cycle.is_closed || progress?.completed_at;
    return `<article class="card history-book-card">${bookCover(cycle.book, false, true)}<div><h3>${escapeHtml(cycle.book.title)}</h3><p class="muted small">${escapeHtml(cycle.book.author)} · ${cycle.book.page_count} páginas</p><p class="small"><strong>Início:</strong> ${escapeHtml(formatDate(cycle.created_at))}${cycle.is_closed ? " · ciclo encerrado" : ""}</p>
      <details class="review-details"><summary>Detalhes e avaliações (${reviews.length})</summary>
        <div class="review-list">${reviews.length ? reviews.map((review) => `<div class="review-item">${memberProfileLink(review.user_id, review.name)} <span class="review-rating">${review.rating}/5 ★</span>${review.review_text ? `<p>${escapeHtml(review.review_text)}</p>` : ""}</div>`).join("") : `<p class="muted small">Ainda não há avaliações.</p>`}</div>
        ${canReview ? `<form class="form review-form" data-form="cycle-review" data-cycle-id="${cycle.id}">
          <div class="field"><label for="rating-${cycle.id}">Sua nota</label><select class="select" id="rating-${cycle.id}" name="rating" required><option value="">Escolha de 1 a 5</option>${[1, 2, 3, 4, 5].map((rating) => `<option value="${rating}" ${mine?.rating === rating ? "selected" : ""}>${rating} ${rating === 1 ? "estrela" : "estrelas"}</option>`).join("")}</select></div>
          <div class="field"><label for="review-${cycle.id}">Sua avaliação (opcional)</label><textarea class="textarea" id="review-${cycle.id}" name="review_text" maxlength="2000">${escapeHtml(mine?.review_text || "")}</textarea></div>
          <button type="submit" class="btn btn-secondary">${mine ? "Atualizar avaliação" : "Salvar avaliação"}</button>
        </form>` : `<p class="muted small">Conclua o livro ou aguarde o encerramento do ciclo para avaliar.</p>`}
      </details></div></article>`;
  }).join("")}</div>` : `<div class="empty">O histórico aparecerá depois do primeiro ciclo.</div>`}</section>`;
}

function membersView(group, user) {
  return `<section class="card"><div class="section-head"><div><div class="eyebrow">Comunidade</div><h2>${group.members.length} membro(s)</h2></div></div><div class="member-list">${group.members.map((member) => `<div class="member"><div class="member-info"><span class="avatar">${escapeHtml(initials(member.name))}</span><div>${memberProfileLink(member.id, member.name)}<div class="small muted">${member.role === "host" ? "Organizador" : "Membro"}${member.chat_muted ? " · Silenciado no chat" : ""}</div></div></div>${member.id === user.id ? `<span class="badge">Você</span>` : group.my_role === "host" && member.role !== "host" ? `<div class="member-actions"><button class="btn btn-ghost btn-compact" type="button" data-mute-member="${member.id}" aria-label="${member.chat_muted ? "Reativar mensagens de" : "Silenciar"} ${escapeHtml(member.name)}">${member.chat_muted ? "Reativar" : "Silenciar"}</button><button class="btn btn-danger btn-compact" data-remove-member="${member.id}" aria-label="Remover ${escapeHtml(member.name)} do clube">Remover</button></div>` : ""}</div>`).join("")}</div></section>`;
}

function memberSummary(group, user) {
  return `<aside class="card"><div class="eyebrow">Quem lê com você</div><h3>${group.members.length} ${group.members.length === 1 ? "pessoa" : "pessoas"}</h3><div class="member-list">${group.members.slice(0, 5).map((member) => `<div class="member"><div class="member-info"><span class="avatar">${escapeHtml(initials(member.name))}</span><div>${memberProfileLink(member.id, member.name)}<div class="small muted">${member.role === "host" ? "Organizador" : "Membro"}</div></div></div>${member.id === user.id ? `<span class="badge">Você</span>` : group.my_role === "host" && member.role !== "host" ? `<button class="btn btn-danger btn-compact" data-remove-member="${member.id}" aria-label="Remover ${escapeHtml(member.name)} do clube">Remover</button>` : ""}</div>`).join("")}</div><button class="link-button" data-group-tab="members">Ver todas as pessoas ↗</button>${group.my_role === "host" ? `<div class="card-actions"><button class="btn btn-danger btn-compact" data-action="delete-group">Excluir clube</button></div>` : ""}</aside>`;
}

export function chatMessagesView(messages, userId, loading = false, polls = []) {
  if (loading) return '<p class="muted small" role="status">Carregando conversa…</p>';
  if (!messages.length) return '<div class="empty"><h3>Comece a conversa</h3><p>Compartilhe ideias, perguntas e impressões sobre a leitura com o clube.</p></div>';
  return messages.map((message) => {
    const poll = polls.find((item) => item.id === message.poll_id);
    return `<article class="chat-message ${message.user_id === userId ? "chat-message-own" : ""}">
    <div class="chat-message-meta">${memberProfileLink(message.user_id, message.author)}<time datetime="${escapeHtml(message.created_at)}">${escapeHtml(String(message.created_at).replace("T", " ").slice(0, 16))}</time></div>
    <p>${escapeHtml(message.content)}</p>${message.poll_id ? poll ? `<div class="poll-options" role="group" aria-label="Opções da enquete"><p class="small muted">${poll.multiple ? "Escolha uma ou mais opções" : "Escolha uma opção"}</p>${poll.options.map((option) => `<label class="poll-option"><span><input type="${poll.multiple ? "checkbox" : "radio"}" name="poll-${poll.id}" data-poll-vote="${poll.id}" value="${option.id}" ${option.selected ? "checked" : ""} /> ${escapeHtml(option.text)}</span><span class="small muted">${option.voters.length} voto(s)${option.voters.length ? ` · ${option.voters.map((voter) => memberProfileLink(voter.id, voter.name)).join(", ")}` : ""}</span></label>`).join("")}${poll.options.some((option) => option.selected) ? `<button type="button" class="link-button" data-poll-clear="${poll.id}">Retirar meu voto</button>` : ""}</div>` : `<p class="small muted">Carregando enquete…</p>` : ""}
  </article>`;
  }).join("");
}

export function chatPermissions(group) {
  const restrictedChat = group.chat_enabled === false;
  return {
    disabled: group.my_role !== "host" && (restrictedChat || group.my_chat_muted),
    restriction: restrictedChat ? "O chat está desativado para membros. Apenas o organizador pode enviar mensagens." : group.my_chat_muted ? "Você foi silenciado pelo organizador." : "",
  };
}

function chatView(group, user, messages, loading, polls, hasOlder) {
  const { disabled, restriction } = chatPermissions(group);
  return `<section class="card club-chat"><div class="section-head"><div><div class="eyebrow">Conversa do clube</div><h2>Chat</h2><p class="muted small">As mensagens ficam disponíveis para os membros deste clube.</p></div>${group.my_role === "host" ? `<button type="button" class="btn btn-ghost btn-compact" data-action="toggle-chat">${group.chat_enabled === false ? "Ativar chat" : "Desativar chat"}</button>` : ""}</div>
    <button type="button" class="btn btn-ghost btn-compact" data-action="older-chat" ${hasOlder ? "" : "hidden"}>Carregar mensagens anteriores</button>
    <div class="chat-messages" role="log" aria-label="Mensagens do clube" aria-live="polite" aria-relevant="additions" tabindex="0" data-chat-messages>${chatMessagesView(messages, user.id, loading, polls)}</div>
    <p class="small muted" data-chat-status role="status"></p>
    <p class="notice" data-chat-restriction role="status" ${restriction ? "" : "hidden"}>${escapeHtml(restriction)}</p>
    <form data-form="chat-message" class="chat-form"><label for="chat-content">Sua mensagem</label><textarea class="textarea" id="chat-content" name="content" rows="2" maxlength="1000" required placeholder="O que achou do livro até agora?" ${disabled ? "disabled" : ""}></textarea><button type="submit" class="btn btn-primary" ${disabled ? "disabled" : ""}>Enviar</button></form>
    ${group.my_role === "host" ? `<div class="card-actions"><button type="button" class="btn btn-secondary" data-action="create-poll">Criar enquete</button></div><p class="small muted">Para silenciar ou reativar membros, acesse a aba Membros.</p>` : ""}
  </section>`;
}

function calendarView(group, events, month, selectedId, loading) {
  const [year, monthNumber] = month.split("-").map(Number);
  const first = new Date(year, monthNumber - 1, 1);
  const days = new Date(year, monthNumber, 0).getDate();
  const monthLabel = first.toLocaleDateString("pt-BR", { month: "long", year: "numeric" });
  const selected = events.find((event) => event.id === selectedId);
  const selectedTime = selected ? eventLocalValue(selected) : "";
  const canEdit = selected && !selected.canceled_at && new Date(selected.starts_at_utc || selected.starts_at) > new Date();
  const labels = { going: "Vou", not_going: "Não vou", maybe: "Talvez" };
  return `<section class="card club-calendar">
    <div class="section-head"><div><div class="eyebrow">Agenda do clube</div><h2>Calendário</h2></div>${group.my_role === "host" ? `<button type="button" class="btn btn-primary" data-action="create-event">Adicionar evento</button>` : ""}</div>
    <div class="calendar-navigation"><button class="btn btn-ghost btn-compact" type="button" data-calendar-step="-1" aria-label="Mês anterior">←</button><h3>${escapeHtml(monthLabel)}</h3><button class="btn btn-ghost btn-compact" type="button" data-calendar-step="1" aria-label="Próximo mês">→</button></div>
    ${loading ? `<p role="status">Carregando eventos…</p>` : ""}
    <div class="calendar-grid">${["Dom", "Seg", "Ter", "Qua", "Qui", "Sex", "Sáb"].map((day) => `<div class="calendar-weekday">${day}</div>`).join("")}
      ${Array.from({ length: first.getDay() }, () => `<div class="calendar-empty"></div>`).join("")}
      ${Array.from({ length: days }, (_, index) => {
        const day = index + 1;
        const date = `${month}-${String(day).padStart(2, "0")}`;
        const dayEvents = events.filter((event) => eventLocalValue(event).slice(0, 10) === date)
          .sort((a, b) => eventLocalValue(a).localeCompare(eventLocalValue(b)));
        return `<div class="calendar-day"><strong>${day}</strong>${dayEvents.map((event) => `<button type="button" class="calendar-event" data-calendar-event="${event.id}" aria-expanded="${event.id === selectedId}">${escapeHtml(eventLocalValue(event).slice(11, 16))} ${escapeHtml(event.title)}${event.canceled_at ? " · Cancelado" : ""}</button>`).join("")}</div>`;
      }).join("")}
    </div>
    ${selected ? `<article class="calendar-details" aria-label="Detalhes do evento">
      <header class="event-details-header"><div><div class="eyebrow">Encontro do clube</div><h3>${escapeHtml(selected.title)}</h3></div><p class="event-date"><span aria-hidden="true">◷</span> ${escapeHtml(formatDate(selectedTime))} às ${escapeHtml(selectedTime.slice(11, 16))}${selected.duration_minutes ? ` · ${selected.duration_minutes} min` : ""}</p></header>
      <div class="event-details-description"><h4>Sobre o evento</h4><p class="event-description">${escapeHtml(selected.description)}</p></div>
      ${selected.book_title ? `<p><strong>Leitura</strong> · ${escapeHtml(selected.book_title)}</p>` : ""}
      ${selected.location ? `<p class="event-description"><strong>Local ou link</strong> · ${escapeHtml(selected.location)}</p>` : ""}
      ${selected.canceled_at ? '<p role="status" class="notice">Evento cancelado.</p>' : `<div class="event-attendance"><h4>Você vai?</h4><p class="small muted">Escolha sua resposta. Você pode alterá-la depois.</p><div class="event-responses">${Object.entries(labels).map(([key, label]) => `<button type="button" class="btn ${selected.my_response === key ? "btn-primary" : "btn-ghost"} btn-compact" data-event-response="${key}" data-event-id="${selected.id}" aria-pressed="${selected.my_response === key}">${label} (${selected.responses[key].length})</button>`).join("")}</div></div>`}
      <div class="event-participants">${Object.entries(labels).map(([key, label]) => `      <div class="event-participant-group"><strong>${label} · ${selected.responses[key].length}</strong><p>${selected.responses[key].length ? selected.responses[key].map((person) => memberProfileLink(person.id, person.name)).join(", ") : "Ninguém ainda"}</p></div>`).join("")}</div>
      ${canEdit ? `<div class="card-actions"><button class="btn btn-secondary" data-action="download-event">Baixar para meu calendário</button>${group.my_role === "host" ? '<button class="btn btn-ghost" data-action="edit-event">Editar evento</button><button class="btn btn-ghost" data-action="cancel-event">Cancelar evento</button>' : ""}</div>` : ""}
    </article>` : `<p class="small muted">Selecione um evento no calendário para ver detalhes e responder.</p>`}
  </section>`;
}

export function pollModal() {
  return `<div class="modal-head"><h2>Criar enquete</h2></div><form class="activity-form" data-form="create-poll">
    <div class="field"><label for="poll-question">Pergunta</label><input class="input" id="poll-question" name="question" maxlength="300" required /></div>
    <div data-poll-options><div class="field"><label for="poll-option-1">Opção 1</label><input class="input" id="poll-option-1" name="option" maxlength="100" required /></div><div class="field"><label for="poll-option-2">Opção 2</label><input class="input" id="poll-option-2" name="option" maxlength="100" required /></div></div>
    <button class="btn btn-ghost btn-compact" type="button" data-action="add-poll-option">Adicionar opção</button>
    <label class="activity-checkbox"><input type="checkbox" name="multiple" /> Permitir múltiplas respostas</label>
    <div class="card-actions"><button class="btn btn-ghost" type="button" data-action="close-modal">Cancelar</button><button class="btn btn-primary" type="submit">Publicar enquete</button></div>
  </form>`;
}

export function eventModal(group, event = null) {
  const cycles = new Map([group.current_cycle, ...group.history].filter(Boolean).map((cycle) => [cycle.id, cycle.book.title]));
  if (event?.cycle_id && !cycles.has(event.cycle_id)) cycles.set(event.cycle_id, event.book_title);
  const selectedCycle = event ? event.cycle_id : group.current_cycle?.id;
  const timeZone = Intl.DateTimeFormat().resolvedOptions().timeZone;
  return `<div class="modal-head"><h2>${event ? "Editar evento" : "Adicionar evento"}</h2></div><form class="activity-form" data-form="create-event" data-group-id="${group.id}" data-event-id="${event?.id ?? ""}">
    <div class="field"><label for="event-title">Título</label><input class="input" id="event-title" name="title" maxlength="100" value="${escapeHtml(event?.title ?? "")}" required /></div>
    <div class="field"><label for="event-date">Data e hora</label><input class="input" id="event-date" name="starts_at" type="datetime-local" value="${event ? escapeHtml(eventLocalValue(event)) : ""}" required /><span class="small muted">Fuso do dispositivo: ${escapeHtml(timeZone)}</span></div>
    <div class="field"><label for="event-duration">Duração em minutos</label><input class="input" id="event-duration" name="duration_minutes" type="number" min="15" max="480" value="${event?.duration_minutes ?? 60}" required /></div>
    <div class="field"><label for="event-cycle">Leitura</label><select class="select" id="event-cycle" name="cycle_id"><option value="">Sem vínculo com uma leitura</option>${[...cycles].map(([id, title]) => `<option value="${id}" ${id === selectedCycle ? "selected" : ""}>${escapeHtml(title)}</option>`).join("")}</select></div>
    <div class="field"><label for="event-location">Local ou link</label><input class="input" id="event-location" name="location" value="${escapeHtml(event?.location ?? "")}" maxlength="300" /></div>
    <div class="field"><label for="event-description">Descrição</label><textarea class="textarea" id="event-description" name="description" maxlength="2000" required>${escapeHtml(event?.description ?? "")}</textarea></div>
    <div class="card-actions"><button class="btn btn-ghost" type="button" data-action="close-modal">Voltar</button><button class="btn btn-primary" type="submit">${event ? "Salvar evento" : "Criar evento"}</button></div>
  </form>`;
}

export function cancelEventModal(group, event) {
  return `<div class="modal-head"><h2>Cancelar evento?</h2></div>
    <p><strong>${escapeHtml(event.title)}</strong> aparecerá como cancelado no calendário.</p>
    <form data-form="cancel-event" data-group-id="${group.id}" data-event-id="${event.id}">
      <div class="card-actions"><button class="btn btn-ghost" type="button" data-action="close-modal">Voltar</button><button class="btn btn-danger" type="submit">Cancelar evento</button></div>
    </form>`;
}
export function fixedThemesModal(group, themes) {
  return `<div class="modal-head"><h2>Editar temas fixos</h2></div>
    <form class="form" data-form="fixed-themes" data-group-id="${group.id}">
      ${fixedThemeFields(themes, (group.fixed_themes || []).map((theme) => theme.id))}
      <p class="small muted">A alteração vale para próximas seleções. A leitura atual permanece igual.</p>
      <div class="card-actions"><button type="button" class="btn btn-ghost" data-action="close-modal">Cancelar</button><button type="submit" class="btn btn-primary">Salvar temas</button></div>
    </form>`;
}

export function groupView({ group, user, preview, drawnBook = null, activeTab = "overview", messages = [], messagesLoading = false, hasOlderMessages = false, polls = [], events = [], eventsLoading = false, calendarMonth = "", calendarEventId = null }) {
  const tabs = [["overview", "Visão geral"], ["chat", "Chat"], ["calendar", "Calendário"], ["ranking", "Ranking"], ["history", "Histórico"], ["members", "Membros"], ...(group.my_role === "host" ? [["admin", "Organização"]] : [])];
  const content = activeTab === "ranking" ? rankingView(group)
    : activeTab === "chat" ? chatView(group, user, messages, messagesLoading, polls, hasOlderMessages)
    : activeTab === "calendar" ? calendarView(group, events, calendarMonth, calendarEventId, eventsLoading)
    : activeTab === "history" ? historyView(group, user.id)
      : activeTab === "members" ? membersView(group, user)
        : activeTab === "admin" && group.my_role === "host" ? `<div class="section">${selectionArea(group, preview, drawnBook)}<section class="card"><div class="eyebrow">Configuração do clube</div><h3>Organização</h3><p class="muted small">Modo do clube: <strong>${escapeHtml(themeModeLabel(group.theme_mode))}</strong>${group.fixed_themes?.length ? `<br />Temas: <strong>${group.fixed_themes.map((theme) => escapeHtml(theme.name)).join(", ")}</strong>` : group.fixed_theme ? `<br />Tema: <strong>${escapeHtml(group.fixed_theme.name)}</strong>` : ""}</p>${group.theme_mode === "fixed" ? `<button type="button" class="btn btn-secondary" data-action="edit-fixed-themes">Editar temas</button>` : ""}${group.invite_code ? `<p class="notice"><strong>Código de convite:</strong> ${escapeHtml(group.invite_code)}</p>` : ""}<div class="card-actions">${group.invite_code ? '<button class="btn btn-secondary" data-action="share-invite">Compartilhar convite</button>' : ""}<button class="btn btn-danger" data-action="delete-group">Excluir clube</button></div></section></div>`
          : `<section><div class="section-head"><div><div class="eyebrow">Ciclo atual</div><h2>Livro do mês</h2></div></div>${currentBook(group, user.id)}</section>${group.my_role === "host" ? `<section class="section">${selectionArea(group, preview, drawnBook)}</section>` : ""}${historyView(group, user.id)}`;
  return `<div class="page-enter">
    <section class="group-intro">
      <button class="link-button" data-nav="#/clubs">← Todos os clubes</button>
      <div class="group-meta" style="margin-top:22px"><span class="badge">${group.visibility === "public" ? "Público" : "Privado"}</span>${group.theme_mode ? `<span class="badge accent">${escapeHtml(themeModeLabel(group.theme_mode))}</span>` : ""}<span class="badge">${group.members.length} ${group.members.length === 1 ? "participante" : "participantes"}</span></div>
      <div class="eyebrow">Um espaço para compartilhar histórias</div>
      <h2>${escapeHtml(group.name)}</h2>
      <p class="muted">${escapeHtml(group.description || "Um clube para quem ama ler junto.")}</p>
    </section>
    <div class="club-tabs" role="tablist" aria-label="Áreas do clube">${tabs.map(([id, label]) => `<button class="club-tab ${activeTab === id ? "active" : ""}" type="button" data-group-tab="${id}" id="club-tab-${id}" role="tab" aria-controls="club-panel" aria-selected="${activeTab === id}" tabindex="${activeTab === id ? 0 : -1}">${label}</button>`).join("")}</div>
    <div class="${activeTab === "overview" ? "split" : ""}">
      <div id="club-panel" role="tabpanel" aria-labelledby="club-tab-${activeTab}" tabindex="0">${content}</div>
      ${activeTab === "overview" ? memberSummary(group, user) : ""}
    </div>
  </div>`;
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

import { eventLocalValue } from "../calendar.js";
