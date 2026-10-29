import { escapeHtml } from "../ui.js?v=20261029.1";

export function authView({ mode, themes }) {
  const register = mode === "register";
  return `
    <div class="auth-layout">
      <section class="auth-side">
        <div class="brand"><span class="brand-mark">✦</span><span>bookclub.</span></div>
        <div>
          <div class="eyebrow">Um clube para cada história</div>
          <h1>Boas histórias merecem ser compartilhadas.</h1>
          <p>Encontre sua próxima leitura, reúna pessoas e acompanhe cada capítulo de uma experiência em conjunto.</p>
        </div>
        <div class="auth-art" aria-hidden="true"><div class="auth-art-book">I</div><div class="auth-art-book">II</div><div class="auth-art-book">III</div></div>
        <p class="small">Leia no seu ritmo. Compartilhe a descoberta.</p>
      </section>
      <section class="auth-panel">
        <div class="auth-card">
          <div class="eyebrow">${register ? "Criar conta" : "Bem-vindo de volta"}</div>
          <h2>${register ? "Monte seu perfil de leitura" : "Entre no seu clube"}</h2>
          <p class="muted">${register ? "Escolha seus temas favoritos agora e adicione livros lidos depois, no seu perfil." : "Use sua conta para continuar acompanhando os clubes."}</p>
          <form class="form" data-form="auth">
            ${register ? `<div class="field"><label>Nome</label><input class="input" name="name" required minlength="2" placeholder="Seu nome" /></div>` : ""}
            <div class="field"><label>E-mail</label><input class="input" name="email" type="email" required placeholder="voce@email.com" /></div>
            <div class="field"><label>Senha</label><input class="input" name="password" type="password" required minlength="8" placeholder="Mínimo de 8 caracteres" /></div>
            ${register ? `
              <div class="field">
                <label>Temas que você gosta <span class="muted">(opcional)</span></label>
                <div class="check-grid">
                  ${themes.map((theme) => `<label class="check-chip"><input type="checkbox" name="theme_ids" value="${theme.id}" /><span>${escapeHtml(theme.name)}</span></label>`).join("")}
                </div>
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

