import { bookCover, escapeHtml, progressBar, themeModeLabel } from "../ui.js?v=20261111.1";
import { fixedThemeFields } from "./group-themes.js?v=20261210.1";

function groupCard(group) {
  const isHost = group.my_role === "host";
  return `
    <article class="card clickable club-card">
      <div class="club-card-top"><span class="club-symbol" aria-hidden="true">${escapeHtml(group.name.trim().charAt(0).toUpperCase() || "B")}</span><span class="club-card-type">${isHost ? "Seu clube" : group.my_role ? "Você participa" : "Comunidade aberta"}</span></div>
      <div class="badges">
        <span class="badge">${group.visibility === "public" ? "Público" : "Privado"}</span>
        <span class="badge accent">${escapeHtml(themeModeLabel(group.theme_mode))}</span>
      </div>
      <h3>${escapeHtml(group.name)}</h3>
      <p class="muted small club-description">${escapeHtml(group.description || "Um espaço para ler e conversar sobre livros.")}</p>
      <p class="small club-meta"><span aria-hidden="true">◉</span> ${group.member_count} ${group.member_count === 1 ? "pessoa" : "pessoas"}${group.fixed_themes?.length ? ` <span aria-hidden="true">·</span> ${group.fixed_themes.map((theme) => escapeHtml(theme.name)).join(", ")}` : group.fixed_theme_name ? ` <span aria-hidden="true">·</span> ${escapeHtml(group.fixed_theme_name)}` : ""}</p>
      <div class="card-actions">
        ${group.my_role
          ? `<button class="btn btn-secondary" data-open-group="${group.id}">Acessar clube <span aria-hidden="true">↗</span></button>`
          : `<button class="btn btn-ghost" data-join-group="${group.id}">Participar <span aria-hidden="true">↗</span></button>`}
      </div>
    </article>`;
}

function featuredReading(group, user) {
  const cycle = group?.current_cycle;
  if (!cycle) return "";
  const mine = cycle.progress.find((item) => item.user_id === user.id);
  const percentage = mine?.percentage || 0;
  return `<section class="reading-feature page-enter" aria-labelledby="reading-title">
    <div><div class="eyebrow">Na sua estante agora</div><h2 id="reading-title">Seu próximo capítulo começa aqui.</h2>
      <p class="muted">A leitura de <strong>${escapeHtml(group.name)}</strong> está em andamento. Continue de onde parou.</p>
      <div class="stat-strip"><div class="stat-item"><strong>${percentage}%</strong><span>do livro lido</span></div><div class="stat-item"><strong>${cycle.progress.length}</strong><span>participantes</span></div><div class="stat-item"><strong>${cycle.book.page_count}</strong><span>páginas no total</span></div></div>
    </div>
    <div class="reading-actions"><div class="reading-book">${bookCover(cycle.book)}<div><div class="eyebrow">Livro do momento</div><div class="badges">${cycle.theme ? `<span class="badge accent">${escapeHtml(cycle.theme.name)}</span>` : ""}</div><h3>${escapeHtml(cycle.book.title)}</h3><p class="muted small">${escapeHtml(cycle.book.author)}</p>${progressBar(percentage, `Seu progresso em ${cycle.book.title}`)}<span class="small muted">${mine?.current_page || 0} de ${cycle.book.page_count} páginas</span></div></div><button class="btn btn-primary" data-open-group="${group.id}">Continuar leitura <span aria-hidden="true">↗</span></button></div>
  </section>`;
}

function upcomingMeetings(events) {
  if (!events.length) return "";
  const format = new Intl.DateTimeFormat("pt-BR", { dateStyle: "medium", timeStyle: "short" });
  return `<section class="section" aria-labelledby="upcoming-meetings">
    <div class="section-head"><h2 id="upcoming-meetings">Próximos encontros</h2></div>
    <div class="agenda-list">${events.map((event) => {
      const date = new Date(event.starts_at);
      const month = `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}`;
      return `<article class="card upcoming-meeting">
        <div><h3>${escapeHtml(event.title)}</h3><p class="muted small">${escapeHtml(event.group_name)} · <time datetime="${escapeHtml(event.starts_at)}">${escapeHtml(format.format(date))}</time></p></div>
        <a class="btn btn-secondary btn-compact" href="#/group/${event.group_id}/calendar/${month}/${event.id}">Ver na agenda</a>
      </article>`;
    }).join("")}</div>
  </section>`;
}

export function dashboardView({ user, groups, featuredGroup = null, readBookCount = 0, clubsOnly = false, upcoming = [] }) {
  const mine = groups.filter((group) => group.my_role);
  const discover = groups.filter((group) => !group.my_role);
  return `<div class="page-enter">
    <div class="topbar dashboard-heading">
      <div>
        <div class="eyebrow">${clubsOnly ? "Comunidades de leitura" : "Seu espaço de leitura"}</div>
        <h2>${clubsOnly ? "Encontre sua comunidade." : `Olá, ${escapeHtml(user.name.split(" ")[0])}<span class="heading-accent">.</span>`}</h2>
        <p class="muted">${clubsOnly ? "Seus clubes, suas conversas e novas histórias para descobrir." : "Sua próxima boa leitura fica ainda melhor em companhia."}</p>
      </div>
      <div class="toolbar">
        <button class="btn btn-ghost" data-action="join-code">Tenho um convite</button>
        <button class="btn btn-primary" data-action="create-group"><span aria-hidden="true">＋</span> Novo clube</button>
      </div>
    </div>

    ${clubsOnly ? "" : `
      <section class="hero" aria-labelledby="home-hero-title">
        <div class="hero-copy">
          <div class="eyebrow">Histórias que conectam</div>
          <h1 id="home-hero-title">Ler é bom.<br /><em>Juntos, é melhor.</em></h1>
          <p class="muted">Crie seu clube, descubra livros e compartilhe cada capítulo com pessoas que amam ler.</p>
          <div class="card-actions">
            <button class="btn btn-primary" data-action="create-group">Começar um clube <span aria-hidden="true">↗</span></button>
            <button class="btn btn-ghost" data-nav="#/clubs">Descobrir clubes</button>
          </div>
        </div>
        <div class="hero-art" aria-hidden="true"><div class="hero-edition"><span class="hero-edition-top">BOOKCLUB / 001</span><span class="hero-edition-symbol">&</span><span class="hero-edition-title">As melhores<br />histórias são<br /><i>compartilhadas.</i></span><span class="hero-edition-bottom">UMA COMUNIDADE DE LEITORES ✳</span></div></div>
      </section>
      <section class="dashboard-overview" aria-label="Sua atividade em números">
        <div><span class="overview-number">${mine.length.toString().padStart(2, "0")}</span><span class="overview-label">${mine.length === 1 ? "clube que você participa" : "clubes que você participa"}</span></div>
        <div><span class="overview-number">${readBookCount.toString().padStart(2, "0")}</span><span class="overview-label">${readBookCount === 1 ? "livro no seu histórico" : "livros no seu histórico"}</span></div>
        <button class="overview-discover" data-nav="#/explore">Explore o catálogo <span aria-hidden="true">↗</span></button>
      </section>
      `}
    ${clubsOnly ? "" : featuredReading(featuredGroup, user)}
    ${clubsOnly ? "" : upcomingMeetings(upcoming)}

    <section class="section">
      <div class="section-head"><div><div class="eyebrow">Onde a leitura acontece</div><h2>Meus clubes</h2></div><span class="section-count">${mine.length} ${mine.length === 1 ? "clube" : "clubes"}</span></div>
      ${mine.length ? `<div class="grid clubs-grid">${mine.map(groupCard).join("")}</div>` : `<div class="empty"><h3>Uma história começa por aqui.</h3><p>Crie seu primeiro clube ou encontre uma comunidade para ler junto.</p><button class="btn btn-primary" data-action="create-group">Criar meu clube</button></div>`}
    </section>

    <section class="section">
      <div class="section-head"><div><div class="eyebrow">Novas conversas</div><h2>Descubra outros clubes</h2></div><span class="section-count">${discover.length} disponíveis</span></div>
      ${discover.length ? `<div class="grid clubs-grid">${discover.map(groupCard).join("")}</div>` : `<div class="empty"><h3>Você está em dia com os clubes.</h3><p>Novas comunidades aparecerão aqui quando forem criadas.</p></div>`}
    </section></div>`;
}

export function createGroupModal(themes) {
  return `
    <div class="modal-head"><div><div class="eyebrow">Novo espaço</div><h2>Criar clube</h2></div><button class="icon-button" type="button" data-action="close-modal" aria-label="Fechar janela">×</button></div>
    <form class="form" data-form="create-group">
      <div class="field"><label for="new-club-name">Nome do clube</label><input class="input" id="new-club-name" name="name" required minlength="2" placeholder="Ex.: Leituras de domingo" /></div>
      <div class="field"><label for="new-club-description">Descrição</label><textarea class="textarea" id="new-club-description" name="description" placeholder="Qual é a proposta do grupo?"></textarea></div>
      <div class="field"><label for="new-club-visibility">Visibilidade</label><select class="select" id="new-club-visibility" name="visibility"><option value="public">Público</option><option value="private">Privado</option></select></div>
      <div class="field"><label for="new-club-mode">Como definir o tema</label><select class="select" id="new-club-mode" name="theme_mode" data-theme-mode><option value="free">Livre</option><option value="fixed">Fixo</option><option value="rotating_match">Preferências</option></select></div>
      <div data-fixed-theme hidden>${fixedThemeFields(themes)}</div>
      <div class="notice" data-preferences-notice hidden>No modo “Preferências”, o sistema escolhe um tema presente nas preferências de pelo menos um membro e favorece temas ainda não usados recentemente.</div>
      <button class="btn btn-primary" type="submit">Criar clube</button>
    </form>`;
}

export function joinCodeModal(code = "") {
  return `
    <div class="modal-head"><div><div class="eyebrow">Clube privado</div><h2>Entrar com código</h2></div><button class="icon-button" type="button" data-action="close-modal" aria-label="Fechar janela">×</button></div>
    <form class="form" data-form="join-code">
      <div class="field"><label for="invite-code">Código de convite</label><input class="input" id="invite-code" name="invite_code" required maxlength="64" autocomplete="off" value="${escapeHtml(code)}" placeholder="Cole o código enviado pelo host" /></div>
      <p class="muted small">Peça o código ao host do clube. Depois de entrar, o grupo passa a aparecer na sua lista.</p>
      <button class="btn btn-primary" type="submit">Entrar no clube</button>
    </form>`;
}

export function shareInviteModal(link) {
  return `<div class="modal-head"><h2>Compartilhar convite</h2></div>
    <p>Quem tiver o link poderá solicitar entrada usando o código já preenchido.</p>
    <div class="field"><label for="share-invite-link">Link do clube</label><input class="input" id="share-invite-link" readonly value="${escapeHtml(link)}"></div>
    <div class="card-actions">
      <button class="btn btn-ghost" type="button" data-action="close-modal">Fechar</button>
      <button class="btn btn-primary" type="button" data-action="copy-invite">Copiar link</button>
    </div>`;
}

