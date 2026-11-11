import path from 'node:path';
import { writeFile } from 'node:fs/promises';
import { pathToFileURL } from 'node:url';
import { shell } from '../frontend/js/ui.js';
import { exploreView, bookDetailModal } from '../frontend/js/views/explore.js';
import { profileView } from '../frontend/js/views/profile.js';
import { groupView } from '../frontend/js/views/group.js';

const cwd = process.cwd();
const qaDir = path.join(cwd, '.bookclub-qa');
const styles = ['styles.css', 'editorial.css'].map(file =>
  `<link rel="stylesheet" href="${pathToFileURL(path.join(cwd, 'frontend', file)).href}" />`).join('');
const head = `<!doctype html><html lang="pt-BR"><head><meta charset="UTF-8"/><meta name="viewport" content="width=device-width, initial-scale=1"/>${styles}</head><body>`;
const user = { id: 1, name: 'Ana Martins', email: 'ana@example.com', themes: [{ id: 1, name: 'Clássicos' }] };
const themes = [{ id: 1, name: 'Clássicos' }, { id: 2, name: 'Romance' }, { id: 3, name: 'Ficção científica' }];
const books = [
  { id: 1, title: 'Dom Casmurro', author: 'Machado de Assis', themes: ['Clássicos'], page_count: 256 },
  { id: 2, title: 'O Conto da Aia', author: 'Margaret Atwood', themes: ['Ficção científica'], page_count: 368 },
  { id: 3, title: 'Orgulho e Preconceito', author: 'Jane Austen', themes: ['Romance'], page_count: 424 },
  { id: 4, title: 'A Vida Invisível de Eurídice Gusmão', author: 'Martha Batalha', themes: ['Romance'], page_count: 192 },
];
const group = {
  id: 7, name: 'Clube das Histórias', description: 'Leituras que aproximam pessoas e transformam nossos encontros.',
  visibility: 'public', theme_mode: 'free', my_role: 'member', current_cycle: null, history: [],
  members: [{ id: 1, name: 'Ana Martins', role: 'member' }, { id: 2, name: 'Carla Oliveira', role: 'host' }]
};
const pages = {
  explore: shell({ user, active: 'explore', content: exploreView({ books, themes, readBooks: [books[0]] }) }),
  profile: shell({ user, active: 'profile', content: profileView({ user, themes, readBooks: books.slice(0, 2) }) }),
  group: shell({ user, active: 'groups', content: groupView({ user, group, preview: null }) }),
  modal: shell({ user, active: 'explore', content: exploreView({ books, themes, readBooks: [] }) })
};

for (const [name, body] of Object.entries(pages)) {
  const popup = name === 'modal' ? `<div id="modal-root"><div class="modal-backdrop"><div class="modal" role="dialog" aria-modal="true">${bookDetailModal(books[3])}</div></div></div>` : '<div id="modal-root"></div>';
  await writeFile(path.join(qaDir, `${name}.html`), head + `<div id="app">${body}</div>${popup}</body></html>`, 'utf8');
}
console.log('Páginas de QA geradas com as views reais:', Object.keys(pages).join(', '));
