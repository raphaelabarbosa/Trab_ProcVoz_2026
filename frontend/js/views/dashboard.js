import { bookCover, escapeHtml, progressBar, themeModeLabel } from "../ui.js?v=20261029.1";

function groupCard(group) {
  const mine = Boolean(group.my_role);
  return `
    <article class="card clickable">
      <div class="badges">
        <span class="badge">${group.visibility === "public" ? "Público" : "Privado"}</span>
        <span class="badge accent">${escapeHtml(themeModeLabel(group.theme_mode))}</span>
      </div>
      <h3>${escapeHtml(group.name)}</h3>
      <p class="muted small">${escapeHtml(group.description || "Clube de leitura")}</p>
      <p class="small"><strong>${group.member_count}</strong> membro(s)${group.fixed_theme_name ? ` • ${escapeHtml(group.fixed_theme_name)}` : ""}</p>
      <div class="card-actions">
        ${mine
          ? `<button class="btn btn-secondary" data-open-group="${group.id}">Abrir clube</button>`
          : `<button class="btn btn-primary" data-join-group="${group.id}">Entrar no clube</button>`}
      </div>
    </article>`;
}

function featuredReading(group, user) {
  const cycle = group?.current_cycle;
  if (!cycle) return "";
  const mine = cycle.progress.find((item) => item.user_id === user.id);
  const percentage = mine?.percentage || 0;
  return `<section class="reading-feature page-enter">
    <div><div class="eyebrow">Continue sua leitura</div><h2>O clube está virando a página.</h2>
      <p class="muted">Você está lendo com <strong>${escapeHtml(group.name)}</strong>. Registre seu avanço e acompanhe o ritmo da comunidade.</p>
      <div class="stat-strip"><div class="stat-item"><strong>${percentage}%</strong><span>seu progresso</span></div><div class="stat-item"><strong>${cycle.progress.length}</strong><span>leitores no ciclo</span></div><div class="stat-item"><strong>${cycle.book.page_count}</strong><span>páginas no livro</span></div></div>
    </div>
    <div class="reading-actions"><div class="reading-book">${bookCover(cycle.book)}<div><div class="badges">${cycle.theme ? `<span class="badge accent">${escapeHtml(cycle.theme.name)}</span>` : ""}</div><h3>${escapeHtml(cycle.book.title)}</h3><p class="muted small">${escapeHtml(cycle.book.author)}</p>${progressBar(percentage, `Seu progresso em ${cycle.book.title}`)}<span class="small muted">${mine?.current_page || 0} de ${cycle.book.page_count} páginas</span></div></div><button class="btn btn-primary" data-open-group="${group.id}">Continuar leitura</button></div>
  </section>`;
}

export function dashboardView({ user, groups, featuredGroup = null, readBookCount = 0, clubsOnly = false }) {
  const mine = groups.filter((group) => group.my_role);
  const discover = groups.filter((group) => !group.my_role);
  return `<div class="page-enter">
    <div class="topbar">
      <div>
        <div class="eyebrow">${clubsOnly ? "Seus espaços" : "Olá, " + escapeHtml(user.name.split(" ")[0])}</div>
        <h2>${clubsOnly ? "Clubes de leitura" : "Sua estante coletiva"}</h2>
        <p class="muted">${clubsOnly ? "Acompanhe os clubes em que participa ou descubra novos grupos." : "Escolha uma conversa, acompanhe seu livro do mês e continue de onde parou."}</p>
      </div>
      <div class="toolbar">
        <button class="btn btn-ghost" data-action="join-code">Entrar com código</button>
        <button class="btn btn-primary" data-action="create-group">＋ Criar clube</button>
      </div>
    </div>

    ${clubsOnly ? "" : `
      <section class="hero">
        <div>
          <div class="eyebrow">Próxima leitura</div>
          <h1>Um livro novo para todo mundo.</h1>
          <p class="muted">O host pode cruzar o histórico dos membros com o tema do clube e retirar automaticamente os livros já lidos antes da escolha.</p>
          <div class="card-actions">
            <button class="btn btn-primary" data-action="create-group">Criar um clube</button>
            <button class="btn btn-ghost" data-nav="#/clubs">Explorar clubes</button>
          </div>
        </div>
        <div class="hero-art" aria-hidden="true"><div class="book-stack"><span></span><span></span><span></span></div></div>
      </section>
      `}
    ${clubsOnly ? "" : featuredReading(featuredGroup, user)}

    <section class="section">
      <div class="section-head"><div><div class="eyebrow">Minha leitura</div><h2>Meus clubes</h2></div>${clubsOnly ? "" : `<span class="badge">${readBookCount} livro(s) no histórico</span>`}</div>
      ${mine.length ? `<div class="grid">${mine.map(groupCard).join("")}</div>` : `<div class="empty"><h3>Nenhum clube ainda</h3><p>Crie um grupo ou entre em um clube público para começar.</p></div>`}
    </section>

    <section class="section">
      <div class="section-head"><div><div class="eyebrow">Descobrir</div><h2>Clubes públicos</h2></div></div>
      ${discover.length ? `<div class="grid">${discover.map(groupCard).join("")}</div>` : `<div class="empty">Você já participa de todos os clubes públicos disponíveis.</div>`}
    </section></div>`;
}

export function createGroupModal(themes) {
  return `
    <div class="modal-head"><div><div class="eyebrow">Novo espaço</div><h2>Criar clube</h2></div><button class="icon-button" data-action="close-modal">×</button></div>
    <form class="form" data-form="create-group">
      <div class="field"><label>Nome do clube</label><input class="input" name="name" required minlength="2" placeholder="Ex.: Leituras de domingo" /></div>
      <div class="field"><label>Descrição</label><textarea class="textarea" name="description" placeholder="Qual é a proposta do grupo?"></textarea></div>
      <div class="field"><label>Visibilidade</label><select class="select" name="visibility"><option value="public">Público</option><option value="private">Privado</option></select></div>
      <div class="field"><label>Como definir o tema</label><select class="select" name="theme_mode" data-theme-mode><option value="free">Livre</option><option value="fixed">Fixo</option><option value="rotating_match">Preferências</option></select></div>
      <div class="field" data-fixed-theme hidden><label>Tema fixo</label><select class="select" name="fixed_theme_id"><option value="">Selecione…</option>${themes.map((t) => `<option value="${t.id}">${escapeHtml(t.name)}</option>`).join("")}</select></div>
      <div class="notice" data-preferences-notice hidden>No modo “Preferências”, o sistema escolhe um tema presente nas preferências de pelo menos um membro e favorece temas ainda não usados recentemente.</div>
      <button class="btn btn-primary" type="submit">Criar clube</button>
    </form>`;
}

export function joinCodeModal() {
  return `
    <div class="modal-head"><div><div class="eyebrow">Clube privado</div><h2>Entrar com código</h2></div><button class="icon-button" data-action="close-modal">×</button></div>
    <form class="form" data-form="join-code">
      <div class="field"><label>Código de convite</label><input class="input" name="invite_code" required maxlength="64" autocomplete="off" placeholder="Cole o código enviado pelo host" /></div>
      <p class="muted small">Peça o código ao host do clube. Depois de entrar, o grupo passa a aparecer na sua lista.</p>
      <button class="btn btn-primary" type="submit">Entrar no clube</button>
    </form>`;
}

