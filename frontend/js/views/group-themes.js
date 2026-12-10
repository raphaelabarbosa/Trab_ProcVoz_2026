import { escapeHtml } from "../ui.js?v=20261111.1";

export function fixedThemeFields(themes, selectedIds = []) {
  return `<div class="field fixed-theme-fields" role="group" aria-label="Temas fixos">
    <span class="field-label">Temas fixos</span>
    <p class="small muted">Escolha um ou mais temas. Livros de qualquer tema escolhido podem participar do sorteio.</p>
    <div class="check-grid">${themes.map((theme) => `<label class="check-chip"><input type="checkbox" name="fixed_theme_ids" value="${theme.id}" ${selectedIds.includes(theme.id) ? "checked" : ""} /><span>${escapeHtml(theme.name)}</span></label>`).join("")}</div>
  </div>`;
}
