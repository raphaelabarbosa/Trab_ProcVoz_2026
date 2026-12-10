import { escapeHtml } from "../ui.js?v=20261111.1";

export function authView({ mode, themes, hasInvite = false }) {
  const register = mode === "register";
  return `
    <div class="auth-layout">
      <section class="auth-side">
        <div class="brand"><span class="brand-mark">b.</span><span>bookclub<span class="brand-dot">.</span></span></div>
        <div class="auth-intro">
          <div class="eyebrow">Sua comunidade literária</div>
          <h1>Todo livro fica melhor <em>quando vira conversa.</em></h1>
          <p>Um espaço para descobrir novas histórias, encontrar leitores e viver cada capítulo em companhia.</p>
        </div>
        <div class="auth-art" aria-hidden="true"><div class="auth-art-book"><span>BOOKCLUB</span><strong>Leia.<br />Sinta.<br />Compartilhe.</strong><small>VOL. 01</small></div><div class="auth-art-note">Uma história leva a outra <span>↗</span></div></div>
        <p class="auth-side-footer small">FEITO PARA QUEM AMA LER <span aria-hidden="true">✳</span> COMUNIDADE BOOKCLUB</p>
      </section>
      <section class="auth-panel">
        <div class="auth-card">
          <div class="auth-card-symbol" aria-hidden="true">✳</div>
          <div class="eyebrow">${register ? "Comece por aqui" : "Que bom ter você de volta"}</div>
          <h2>${register ? "Crie sua conta." : "Entre e fique à vontade."}</h2>
          <p class="muted">${register ? "Sua estante e sua comunidade começam aqui." : "Suas leituras e seus clubes estão à sua espera."}</p>
          ${hasInvite ? '<p class="notice">Entre ou crie uma conta para usar o convite do clube.</p>' : ""}
          <form class="form" data-form="auth">
            ${register ? `<div class="field"><label for="auth-name">Nome</label><input class="input" id="auth-name" name="name" autocomplete="name" required minlength="2" placeholder="Como podemos chamar você?" /></div>` : ""}
            <div class="field"><label for="auth-email">E-mail</label><input class="input" id="auth-email" name="email" type="email" autocomplete="email" required placeholder="voce@email.com" /></div>
            <div class="field"><label for="auth-password">Senha</label><input class="input" id="auth-password" name="password" type="password" autocomplete="${register ? "new-password" : "current-password"}" required minlength="8" placeholder="Mínimo de 8 caracteres" /></div>
            ${register ? `
              <div class="field" role="group" aria-labelledby="auth-themes-label">
                <span class="field-label" id="auth-themes-label">Temas que você gosta <span class="muted">(opcional)</span></span>
                <div class="check-grid">
                  ${themes.map((theme) => `<label class="check-chip"><input type="checkbox" name="theme_ids" value="${theme.id}" /><span>${escapeHtml(theme.name)}</span></label>`).join("")}
                </div>
              </div>` : ""}
            <button class="btn btn-primary" type="submit">${register ? "Criar minha conta" : "Entrar no BookClub"} <span aria-hidden="true">→</span></button>
          </form>
          <div class="auth-switch">
            ${register ? "Já possui conta?" : "Ainda não possui conta?"}
            <button class="link-button" data-action="toggle-auth">${register ? "Entrar" : "Criar conta"}</button>
          </div>
        </div>
      </section>
    </div>`;
}

