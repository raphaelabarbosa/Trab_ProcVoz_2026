import { bookCover, escapeHtml, themeModeLabel } from "../ui.js";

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

export function dashboardView({ user, groups, books = [], externalBooks = [], externalQuery = "", clubsOnly = false }) {
  const mine = groups.filter((group) => group.my_role);
  const discover = groups.filter((group) => !group.my_role);
  return `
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

      <section class="section external-catalog">
        <div class="section-head">
          <div><div class="eyebrow">Open Library</div><h2>Buscar novos livros</h2><p class="muted small">Pesquise por título, autor ou assunto. Os resultados vêm do catálogo público e podem ser adicionados ao BookClub.</p></div>
        </div>
        <form class="catalog-search" data-form="external-search">
          <div class="catalog-search-field">
            <input class="input" name="q" minlength="2" maxlength="120" required autocomplete="off" value="${escapeHtml(externalQuery)}" placeholder="Ex.: Machado de Assis, Tolkien, ficção científica…" data-external-search-input aria-autocomplete="list" aria-expanded="false" aria-controls="book-autocomplete" />
            <div class="book-autocomplete" id="book-autocomplete" data-book-autocomplete role="listbox" hidden></div>
          </div>
          <button class="btn btn-secondary" type="submit">Buscar no Open Library</button>
        </form>
        ${externalBooks.length ? `
          <div class="external-results">
            ${externalBooks.map((book, index) => `
              <article class="catalog-book card external-book">
                ${bookCover(book, false, true)}
                <div class="catalog-book-info">
                  <h3>${escapeHtml(book.title)}</h3>
                  <p class="muted small">${escapeHtml(book.author)} • ${book.page_count} páginas${book.first_publish_year ? ` • ${escapeHtml(book.first_publish_year)}` : ""}</p>
                  ${book.theme_names?.length ? `<div class="badges">${book.theme_names.slice(0, 3).map((theme) => `<span class="badge">${escapeHtml(theme)}</span>`).join("")}</div>` : ""}
                  <div class="card-actions">
                    <button class="btn ${book.already_imported ? "btn-ghost" : "btn-primary"}" data-import-book="${index}" ${book.already_imported ? "disabled" : ""}>${book.already_imported ? "Já cadastrado" : "Adicionar ao catálogo"}</button>
                    <a class="source-link small" href="${escapeHtml(book.source_url)}" target="_blank" rel="noreferrer">Ver no Open Library ↗</a>
                  </div>
                </div>
              </article>`).join("")}
          </div>` : externalQuery ? `<div class="empty">Nenhuma opção encontrada para “${escapeHtml(externalQuery)}”.</div>` : ""}
      </section>

      <section class="section">
        <div class="section-head"><div><div class="eyebrow">Catálogo</div><h2>Livros cadastrados</h2></div><span class="small muted">${books.length} livro(s)</span></div>
        ${books.length ? `<div class="book-catalog">${books.map((book) => `
          <article class="catalog-book card">
            ${bookCover(book, false, true)}
            <div class="catalog-book-info">
              <h3>${escapeHtml(book.title)}</h3>
              <p class="muted small">${escapeHtml(book.author)} • ${book.page_count} páginas</p>
              ${book.themes?.length ? `<div class="badges">${book.themes.slice(0, 2).map((theme) => `<span class="badge">${escapeHtml(theme)}</span>`).join("")}</div>` : ""}
            </div>
          </article>`).join("")}</div>` : `<div class="empty">Ainda não há livros cadastrados.</div>`}
      </section>`}

    <section class="section">
      <div class="section-head"><div><div class="eyebrow">Minha leitura</div><h2>Meus clubes</h2></div></div>
      ${mine.length ? `<div class="grid">${mine.map(groupCard).join("")}</div>` : `<div class="empty"><h3>Nenhum clube ainda</h3><p>Crie um grupo ou entre em um clube público para começar.</p></div>`}
    </section>

    <section class="section">
      <div class="section-head"><div><div class="eyebrow">Descobrir</div><h2>Clubes públicos</h2></div></div>
      ${discover.length ? `<div class="grid">${discover.map(groupCard).join("")}</div>` : `<div class="empty">Você já participa de todos os clubes públicos disponíveis.</div>`}
    </section>`;
}

export function createGroupModal(themes) {
  return `
    <div class="modal-head"><div><div class="eyebrow">Novo espaço</div><h2>Criar clube</h2></div><button class="icon-button" data-action="close-modal">×</button></div>
    <form class="form" data-form="create-group">
      <div class="field"><label>Nome do clube</label><input class="input" name="name" required minlength="2" placeholder="Ex.: Leituras de domingo" /></div>
      <div class="field"><label>Descrição</label><textarea class="textarea" name="description" placeholder="Qual é a proposta do grupo?"></textarea></div>
      <div class="field"><label>Visibilidade</label><select class="select" name="visibility"><option value="public">Público — aparece para todos</option><option value="private">Privado — exige código de convite</option></select></div>
      <div class="field"><label>Como definir o tema</label><select class="select" name="theme_mode" data-theme-mode><option value="free">Livre — qualquer tema</option><option value="fixed">Fixo — escolhido pelo host</option><option value="rotating_match">Preferências — satisfaz ao menos um membro</option></select></div>
      <div class="field" data-fixed-theme hidden><label>Tema fixo</label><select class="select" name="fixed_theme_id"><option value="">Selecione…</option>${themes.map((t) => `<option value="${t.id}">${escapeHtml(t.name)}</option>`).join("")}</select></div>
      <div class="notice">No modo “Preferências”, o sistema escolhe um tema presente nas preferências de pelo menos um membro e favorece temas ainda não usados recentemente.</div>
      <button class="btn btn-primary" type="submit">Criar clube</button>
    </form>`;
}

export function joinCodeModal() {
  return `
    <div class="modal-head"><div><div class="eyebrow">Clube privado</div><h2>Entrar com código</h2></div><button class="icon-button" data-action="close-modal">×</button></div>
    <form class="form" data-form="join-code">
      <div class="field"><label>Código de convite</label><input class="input" name="invite_code" required autocomplete="off" placeholder="Ex.: A1B2C3D4" /></div>
      <p class="muted small">Peça o código ao host do clube. Depois de entrar, o grupo passa a aparecer na sua lista.</p>
      <button class="btn btn-primary" type="submit">Entrar no clube</button>
    </form>`;
}

