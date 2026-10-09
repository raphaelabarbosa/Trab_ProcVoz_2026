import { escapeHtml } from "../ui.js";

export function authView({ mode, themes, books }) {
  const register = mode === "register";
  return `
    <div class="auth-layout">
      <section class="auth-side">
        <div class="brand"><span class="brand-mark">B</span><span>BookClub</span></div>
        <div>
          <div class="eyebrow" style="color:#dcb99f">Leitura em comunidade</div>
          <h1>O próximo livro fica melhor quando todo mundo participa.</h1>
          <p>Crie clubes, encontre leituras que ainda são novas para o grupo e acompanhe o ritmo de cada pessoa ao longo do mês.</p>
        </div>
        <p class="small">Protótipo local • seleção por histórico + preferências</p>
      </section>
      <section class="auth-panel">
        <div class="auth-card">
          <div class="eyebrow">${register ? "Criar conta" : "Bem-vindo de volta"}</div>
          <h2>${register ? "Monte seu perfil de leitura" : "Entre no seu clube"}</h2>
          <p class="muted">${register ? "Preferências e histórico são opcionais e podem ser alterados depois." : "Use sua conta para continuar acompanhando os clubes."}</p>
          <form class="form" data-form="auth">
            ${register ? `<div class="field"><label>Nome</label><input class="input" name="name" required minlength="2" placeholder="Seu nome" /></div>` : ""}
            <div class="field"><label>E-mail</label><input class="input" name="email" type="email" required placeholder="voce@email.com" value="${register ? "" : "ana@example.com"}" /></div>
            <div class="field"><label>Senha</label><input class="input" name="password" type="password" required minlength="8" placeholder="Mínimo de 8 caracteres" value="${register ? "" : "demo1234"}" /></div>
            ${register ? `
              <div class="field">
                <label>Temas que você gosta <span class="muted">(opcional)</span></label>
                <div class="check-grid">
                  ${themes.map((theme) => `<label class="check-chip"><input type="checkbox" name="theme_ids" value="${theme.id}" /><span>${escapeHtml(theme.name)}</span></label>`).join("")}
                </div>
              </div>
              <div class="field">
                <label>Livros que você já leu <span class="muted">(opcional)</span></label>
                <select class="select" name="read_book_ids" multiple size="6">
                  ${books.map((book) => `<option value="${book.id}">${escapeHtml(book.title)} — ${escapeHtml(book.author)}</option>`).join("")}
                </select>
                <span class="small muted">Segure Ctrl para selecionar vários livros.</span>
              </div>` : ""}
            <button class="btn btn-primary" type="submit">${register ? "Criar minha conta" : "Entrar"}</button>
          </form>
          <div class="auth-switch">
            ${register ? "Já possui conta?" : "Ainda não possui conta?"}
            <button class="link-button" data-action="toggle-auth">${register ? "Entrar" : "Criar conta"}</button>
          </div>
        </div>
      </section>
    </div>`;
}

