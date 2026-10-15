import fs from "node:fs/promises";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { Presentation, PresentationFile } from "file:///C:/Users/pedro/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs";

const workspaceDir = "C:/codigos/Processamento de Voz/Trab_ProcVoz_2026/docs/academic";
const skillDir = "C:/Users/pedro/.codex/plugins/cache/openai-primary-runtime/presentations/26.1013.11914/skills/presentations";
const runtimePython = "C:/Users/pedro/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe";
const buildDir = path.join(workspaceDir, ".build");
const outputDir = path.join(workspaceDir, "output");
const finalPath = path.join(outputDir, "bookclub_apresentacao_2026_clara.pptx");

const { makeNativeBulletParagraphs, finalizePresentation } = await import(
  pathToFileURL(path.join(skillDir, "container_tools/artifact_tool_utils.mjs")).href,
);

const C = {
  navy: "#11263D",
  ink: "#183047",
  slate: "#4E6477",
  cream: "#FBF7EF",
  paper: "#FFFDF9",
  orange: "#D9622B",
  gold: "#E7B35C",
  teal: "#2D7C79",
  mist: "#E7EEE9",
  line: "#D8D1C5",
  white: "#FFFFFF",
};
const serif = "Georgia";
const sans = "Aptos";
const W = 1280;
const H = 720;
const M = 76;
const slideCount = 19;

async function imageBytes(file) {
  const bytes = await fs.readFile(file);
  return bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength);
}

function box(slide, x, y, w, h, fill = "none", radius = false, lineFill = "none") {
  return slide.shapes.add({
    geometry: radius ? "roundRect" : "rect",
    position: { left: x, top: y, width: w, height: h },
    fill,
    line: { style: "solid", fill: lineFill, width: lineFill === "none" ? 0 : 1 },
    ...(radius ? { borderRadius: "rounded-xl" } : {}),
  });
}

function text(slide, value, x, y, w, h, style = {}) {
  const shape = slide.shapes.add({
    geometry: "textbox",
    position: { left: x, top: y, width: w, height: h },
    fill: "none",
    line: { style: "solid", fill: "none", width: 0 },
  });
  shape.text = value;
  shape.text.style = {
    typeface: sans,
    fontSize: (style.fontSize ?? 20) + ((style.fontSize ?? 20) >= 38 ? 2 : 1),
    color: C.ink,
    autoFit: "shrinkText",
    ...style,
    fontSize: (style.fontSize ?? 20) + ((style.fontSize ?? 20) >= 38 ? 2 : 1),
  };
  return shape;
}

function bulletList(slide, items, x, y, w, h, fontSize = 22, color = C.ink) {
  const shape = slide.shapes.add({
    geometry: "textbox",
    position: { left: x, top: y, width: w, height: h },
    fill: "none",
    line: { style: "solid", fill: "none", width: 0 },
  });
  shape.text = makeNativeBulletParagraphs(items, {
    marginLeftPoints: 20,
    hangingPoints: 10,
    spaceAfterPoints: 10,
  });
  shape.text.style = { typeface: sans, fontSize: fontSize + 1, color, autoFit: "shrinkText" };
  return shape;
}

function rule(slide, x, y, w, color = C.orange, h = 4) {
  box(slide, x, y, w, h, color);
}

function footer(slide, page) {
  rule(slide, M, 674, W - M * 2, C.line, 1);
  text(slide, "BOOKCLUB  |  Processamento de Voz", M, 687, 280, 18, {
    typeface: sans, fontSize: 10, color: C.slate, bold: true,
  });
  text(slide, String(page).padStart(2, "0"), W - M - 42, 683, 42, 22, {
    typeface: sans, fontSize: 13, color: C.orange, bold: true, align: "right",
  });
}

function title(slide, heading, subtitle, page, options = {}) {
  const dark = options.dark ?? false;
  const fg = dark ? C.cream : C.navy;
  const sub = dark ? "#D5E1DF" : C.slate;
  text(slide, heading, M, 56, options.width ?? 920, 62, {
    typeface: serif, fontSize: 39, color: fg, bold: true,
  });
  if (subtitle) {
    text(slide, subtitle, M, 122, options.width ?? 880, 28, {
      typeface: sans, fontSize: 17, color: sub,
    });
  }
  rule(slide, M, 164, 86, dark ? C.gold : C.orange, 4);
  if (!options.noFooter) footer(slide, page);
}

function sectionChip(slide, label, x, y, color = C.orange) {
  box(slide, x, y, 166, 28, color, true);
  text(slide, label.toUpperCase(), x + 12, y + 6, 142, 14, {
    typeface: sans, fontSize: 10, color: C.white, bold: true, align: "center",
  });
}

function addImage(slide, blob, x, y, w, h, alt, fit = "cover") {
  slide.images.add({
    blob,
    contentType: "image/png",
    alt,
    fit,
    position: { left: x, top: y, width: w, height: h },
    geometry: "roundRect",
    borderRadius: "rounded-xl",
  });
}

function circle(slide, label, x, y, fill, textColor = C.white) {
  const shape = slide.shapes.add({
    geometry: "ellipse",
    position: { left: x, top: y, width: 48, height: 48 },
    fill,
    line: { style: "solid", fill: fill, width: 0 },
  });
  shape.text = label;
  shape.text.style = { typeface: sans, fontSize: 16, bold: true, color: textColor, align: "center", verticalAlignment: "middle" };
}

function step(slide, number, heading, detail, x, y, w, color = C.orange) {
  circle(slide, String(number), x, y, color);
  text(slide, heading, x + 62, y + 1, w - 62, 24, { typeface: sans, fontSize: 20, color: C.navy, bold: true });
  text(slide, detail, x + 62, y + 28, w - 62, 48, { typeface: sans, fontSize: 15, color: C.slate });
}

const presentation = Presentation.create({ slideSize: { width: W, height: H } });
const cover = await imageBytes(path.join(workspaceDir, "assets/bookclub-cover.png"));
const plan1 = await imageBytes(path.join(workspaceDir, "img/Plan1.png"));
const plan2 = await imageBytes(path.join(workspaceDir, "img/Plan2.png"));
const plan3 = await imageBytes(path.join(workspaceDir, "img/Plan3.png"));
const banco = await imageBytes(path.join(workspaceDir, "img/Banco.png"));

// 1. Cover
{
  const s = presentation.slides.add();
  s.background.fill = C.cream;
  addImage(s, cover, 0, 0, W, H, "Ilustração de um clube do livro usando uma plataforma digital");
  box(s, 0, 0, 590, H, { color: C.cream, transparency: 6 });
  rule(s, M, 126, 98, C.orange, 5);
  text(s, "BookClub", M, 174, 440, 80, { typeface: serif, fontSize: 61, color: C.navy, bold: true });
  text(s, "Plataforma para clubes do livro", M, 263, 420, 52, { typeface: sans, fontSize: 27, color: C.ink, bold: true });
  text(s, "Trabalho de Processamento de Voz\n2026.1", M, 342, 310, 54, { typeface: sans, fontSize: 18, color: C.slate });
  text(s, "Raphaela Barbosa  ·  Pedro Cintra  ·  Enzo Sampaio", M, 566, 450, 28, { typeface: sans, fontSize: 14, color: C.ink, bold: true });
  text(s, "Professor Fernando Gil  |  15 de outubro de 2026", M, 598, 420, 22, { typeface: sans, fontSize: 13, color: C.slate });
  text(s, "01", W - M - 42, 683, 42, 22, { typeface: sans, fontSize: 13, color: C.orange, bold: true, align: "right" });
}

// 2. Problem
{
  const s = presentation.slides.add(); s.background.fill = C.paper;
  title(s, "O problema", "Escolher uma leitura em grupo ainda exige tempo e conciliação", 2);
  text(s, "A decisão costuma travar antes de a leitura começar.", M, 204, 590, 54, { typeface: serif, fontSize: 29, color: C.ink, bold: true });
  bulletList(s, ["Escolher o próximo livro consome tempo.", "Integrantes podem já ter lido o livro escolhido.", "Preferências diferentes dificultam a decisão."], M, 292, 560, 180, 22);
  box(s, 692, 215, 430, 260, C.mist, true);
  text(s, "Desafio", 736, 254, 130, 28, { typeface: sans, fontSize: 15, color: C.teal, bold: true });
  text(s, "Como escolher automaticamente um livro que respeite as preferências do grupo e evite leituras repetidas?", 736, 300, 330, 115, { typeface: serif, fontSize: 28, color: C.navy, bold: true });
  rule(s, 736, 433, 260, C.orange, 3);
}

// 3. Solution
{
  const s = presentation.slides.add(); s.background.fill = C.paper;
  title(s, "Nossa solução", "Uma plataforma web para organizar clubes do livro", 3);
  const items = [
    ["Clubes", "Criação de clubes públicos e privados"],
    ["Perfil", "Preferências e histórico de leitura"],
    ["Seleção", "Sorteio automatizado de livros"],
    ["Ciclo", "Progresso dos integrantes no livro do mês"],
  ];
  items.forEach(([h, d], i) => {
    const x = M + (i % 2) * 565; const y = 220 + Math.floor(i / 2) * 175;
    box(s, x, y, 520, 132, i % 2 ? C.mist : "#F5E7DB", true);
    text(s, h, x + 28, y + 24, 180, 30, { typeface: serif, fontSize: 26, color: C.navy, bold: true });
    text(s, d, x + 28, y + 68, 420, 38, { typeface: sans, fontSize: 18, color: C.slate });
  });
}

// 4. Roles
{
  const s = presentation.slides.add(); s.background.fill = C.paper;
  title(s, "Papéis e permissões", "O clube separa a administração do acompanhamento da leitura", 4);
  box(s, 118, 220, 480, 345, "#F3E3D7", true);
  box(s, 664, 220, 480, 345, C.mist, true);
  sectionChip(s, "Host", 158, 252, C.orange);
  sectionChip(s, "Membro", 704, 252, C.teal);
  bulletList(s, ["Cria e configura o clube", "Sorteia e confirma o livro", "Encerra ciclos de leitura", "Gerencia membros e clube"], 158, 312, 388, 200, 19);
  bulletList(s, ["Entra no clube", "Atualiza o progresso", "Acompanha o grupo", "Mantém seu histórico pessoal"], 704, 312, 388, 200, 19);
}

// 5. Early planning
{
  const s = presentation.slides.add(); s.background.fill = C.paper;
  title(s, "Planejamento inicial", "Usuários, funcionalidades e regras foram definidos antes do desenvolvimento", 5);
  addImage(s, plan1, 640, 188, 520, 400, "Diagrama inicial de usuários e clubes", "contain");
  text(s, "Escopo inicial", M, 215, 380, 34, { typeface: serif, fontSize: 30, color: C.navy, bold: true });
  bulletList(s, ["Cadastro, login, preferências e histórico.", "Criação de clubes e gerenciamento de membros.", "Definição dos modos de seleção dos livros."], M, 284, 505, 180, 20);
  text(s, "Diagrama de usuários e clubes", 760, 572, 330, 20, { typeface: sans, fontSize: 12, color: C.slate, align: "center" });
}

// 6. Algorithm planning
{
  const s = presentation.slides.add(); s.background.fill = C.paper;
  title(s, "Planejamento do algoritmo", "O fluxo remove leituras repetidas antes de sortear o próximo título", 6);
  addImage(s, plan2, 660, 188, 480, 380, "Fluxograma inicial do algoritmo", "contain");
  step(s, 1, "Definir o tema", "Tema fixo, livre ou guiado pelas preferências.", M, 216, 530, C.orange);
  step(s, 2, "Listar disponíveis", "Consultar o catálogo local e a Open Library.", M, 306, 530, C.teal);
  step(s, 3, "Excluir leituras", "Remover livros já lidos pelos integrantes.", M, 396, 530, C.orange);
  step(s, 4, "Sortear", "Escolher um candidato restante para o ciclo.", M, 486, 530, C.teal);
  text(s, "Exceção: se não houver inéditos, o clube pode registrar uma releitura.", M, 576, 600, 24, { typeface: sans, fontSize: 14, color: C.slate, italic: true });
}

// 7. Interface planning
{
  const s = presentation.slides.add(); s.background.fill = C.paper;
  title(s, "Planejamento da interface", "Os esboços orientaram as telas e os caminhos do usuário", 7);
  addImage(s, plan3, 610, 180, 560, 405, "Esboço inicial das telas da aplicação", "contain");
  bulletList(s, ["Login e perfil do usuário.", "Preferências e histórico de leitura.", "Criação e entrada em clubes.", "Página do clube e acompanhamento do ciclo atual.", "Área do Host para realizar o sorteio."], M, 225, 470, 310, 19);
}

// 8. Architecture
{
  const s = presentation.slides.add(); s.background.fill = C.paper;
  title(s, "Arquitetura da aplicação", "A aplicação separa interface, regras de negócio e persistência", 8);
  const nodes = [
    ["Navegador", "Frontend\nHTML, CSS e JavaScript", C.orange],
    ["FastAPI", "API\nregras e operações", C.gold],
    ["SQLite", "Banco\npersistência dos dados", C.teal],
  ];
  nodes.forEach(([h, d, color], i) => {
    const x = 126 + i * 370;
    box(s, x, 280, 290, 150, i === 1 ? C.mist : "#F5E7DB", true);
    box(s, x, 280, 290, 10, color, true);
    text(s, h, x + 28, 320, 220, 32, { typeface: serif, fontSize: 30, color: C.navy, bold: true, align: "center" });
    text(s, d, x + 28, 369, 234, 46, { typeface: sans, fontSize: 16, color: C.slate, align: "center" });
    if (i < 2) text(s, "›", x + 308, 326, 44, 40, { typeface: serif, fontSize: 42, color: C.gold, align: "center" });
  });
  text(s, "A divisão mantém cada módulo simples de entender e evoluir.", 276, 503, 728, 26, { typeface: sans, fontSize: 18, color: C.slate, align: "center" });
}

// 9. Technologies
{
  const s = presentation.slides.add(); s.background.fill = C.paper;
  title(s, "Tecnologias utilizadas", "Ferramentas escolhidas para uma aplicação leve e simples de executar", 9);
  const cols = [
    ["Aplicação", ["Python e FastAPI", "HTML, CSS e JavaScript", "SQLite"]],
    ["Catálogo e testes", ["Open Library API", "pytest", "Node.js"]],
    ["Infraestrutura", ["Docker", "Tailscale", "Cloudflare Tunnel"]],
  ];
  cols.forEach(([h, items], i) => {
    const x = 96 + i * 370;
    box(s, x, 245, 322, 250, i === 1 ? C.mist : "#F5E7DB", true);
    text(s, h, x + 28, 275, 266, 35, { typeface: serif, fontSize: 25, color: C.navy, bold: true, align: "center" });
    bulletList(s, items, x + 35, 338, 252, 110, 18, C.ink);
  });
}

// 10. Data modeling
{
  const s = presentation.slides.add(); s.background.fill = C.paper;
  title(s, "Modelagem do banco de dados", "Tabelas relacionadas preservam o histórico de leitura de cada clube", 10);
  addImage(s, banco, 615, 178, 550, 410, "Diagrama entidade-relacionamento do BookClub", "contain");
  text(s, "Quatro núcleos de dados", M, 215, 440, 34, { typeface: serif, fontSize: 28, color: C.navy, bold: true });
  bulletList(s, ["Usuários: contas, sessões e preferências.", "Catálogo: livros e temas.", "Clubes: grupos, integrantes e configurações.", "Leituras: ciclos, progresso e histórico pessoal."], M, 282, 490, 225, 19);
  text(s, "A modelagem permite acompanhar cada integrante e manter os ciclos anteriores.", M, 543, 520, 36, { typeface: sans, fontSize: 15, color: C.slate });
}

// 11. Reading history
{
  const s = presentation.slides.add(); s.background.fill = C.paper;
  title(s, "Histórico de leitura", "O histórico reduz a repetição de livros na escolha do clube", 11);
  text(s, "Três formas de registrar uma leitura", M, 220, 520, 40, { typeface: serif, fontSize: 30, color: C.navy, bold: true });
  const cards = [
    ["01", "Catálogo", "Cadastro manual de um livro disponível."],
    ["02", "Skoob", "Importação dos livros já marcados como lidos."],
    ["03", "Clube", "Registro ao concluir uma leitura em grupo."],
  ];
  cards.forEach(([n, h, d], i) => {
    const x = 98 + i * 370;
    circle(s, n, x, 339, i === 1 ? C.teal : C.orange);
    text(s, h, x + 64, 347, 215, 28, { typeface: sans, fontSize: 22, color: C.navy, bold: true });
    text(s, d, x, 412, 285, 62, { typeface: sans, fontSize: 16, color: C.slate, align: "center" });
  });
  text(s, "O perfil permite filtrar o histórico por tema.", M, 548, 500, 25, { typeface: sans, fontSize: 17, color: C.teal, bold: true });
}

// 12. Draw
{
  const s = presentation.slides.add(); s.background.fill = C.paper;
  title(s, "Como funciona o sorteio?", "A seleção combina tema, catálogo e histórico dos integrantes", 12);
  const flow = [
    ["Tema", "Fixo, preferências ou livre"],
    ["Catálogo", "Títulos locais e Open Library"],
    ["Filtro", "Remove livros já lidos"],
    ["Sorteio", "Escolhe um candidato"],
    ["Releitura", "Informa quando faltam inéditos"],
  ];
  flow.forEach(([h, d], i) => {
    const x = 80 + i * 236;
    box(s, x, 310, 194, 138, i % 2 ? C.mist : "#F5E7DB", true);
    text(s, String(i + 1).padStart(2, "0"), x + 18, 330, 38, 22, { typeface: sans, fontSize: 12, color: C.gold, bold: true });
    text(s, h, x + 18, 360, 156, 29, { typeface: serif, fontSize: 23, color: C.navy, bold: true });
    text(s, d, x + 18, 399, 154, 35, { typeface: sans, fontSize: 14, color: C.slate });
    if (i < 4) text(s, "›", x + 194, 352, 42, 34, { typeface: serif, fontSize: 35, color: C.gold, align: "center" });
  });
}

// 13. Default selection
{
  const s = presentation.slides.add(); s.background.fill = C.paper;
  title(s, "Modo padrão de seleção", "Quando não há tema fixo, o sistema encontra uma opção com apoio no grupo", 13);
  const points = [
    ["Preferências", "Considera temas de interesse de pelo menos um membro."],
    ["Histórico", "Prioriza temas nunca utilizados ou usados há mais tempo."],
    ["Empate", "Favorece o tema com mais apoiadores."],
    ["Transparência", "Explica na interface por que o tema foi escolhido."],
  ];
  points.forEach(([h, d], i) => {
    const y = 214 + i * 87;
    circle(s, String(i + 1), 114, y, i % 2 ? C.teal : C.orange);
    text(s, h, 182, y + 2, 200, 28, { typeface: serif, fontSize: 23, color: C.navy, bold: true });
    text(s, d, 390, y + 5, 630, 42, { typeface: sans, fontSize: 17, color: C.slate });
    rule(s, 182, y + 65, 830, C.line, 1);
  });
}

// 14. Cycles
{
  const s = presentation.slides.add(); s.background.fill = C.paper;
  title(s, "Ciclos de leitura", "Cada livro confirmado abre um ciclo que continua disponível no histórico", 14);
  text(s, "Livro confirmado", 96, 256, 250, 34, { typeface: serif, fontSize: 27, color: C.navy, bold: true, align: "center" });
  text(s, "Progresso individual", 506, 256, 270, 34, { typeface: serif, fontSize: 27, color: C.navy, bold: true, align: "center" });
  text(s, "Histórico do clube", 928, 256, 250, 34, { typeface: serif, fontSize: 27, color: C.navy, bold: true, align: "center" });
  box(s, 112, 330, 218, 124, "#F5E7DB", true);
  box(s, 532, 330, 218, 124, C.mist, true);
  box(s, 944, 330, 218, 124, "#F5E7DB", true);
  text(s, "Identificador próprio\npara cada ciclo", 140, 362, 160, 58, { typeface: sans, fontSize: 16, color: C.ink, align: "center" });
  text(s, "Página atual\nde cada membro", 560, 362, 160, 58, { typeface: sans, fontSize: 16, color: C.ink, align: "center" });
  text(s, "Ciclos anteriores\npreservados", 970, 362, 165, 58, { typeface: sans, fontSize: 16, color: C.ink, align: "center" });
  text(s, "›", 348, 357, 130, 38, { typeface: serif, fontSize: 43, color: C.orange, align: "center" });
  text(s, "›", 760, 357, 130, 38, { typeface: serif, fontSize: 43, color: C.orange, align: "center" });
  text(s, "O Host pode sortear novamente antes de confirmar. Um novo ciclo também pode começar no mesmo mês.", 170, 530, 940, 32, { typeface: sans, fontSize: 17, color: C.slate, align: "center" });
}

// 15. Catalog and interface
{
  const s = presentation.slides.add(); s.background.fill = C.paper;
  title(s, "Catálogo e interface", "O catálogo cresce sob demanda e a interface organiza a leitura em grupo", 15);
  box(s, 108, 230, 480, 315, "#F5E7DB", true);
  box(s, 692, 230, 480, 315, C.mist, true);
  text(s, "Catálogo", 150, 270, 396, 32, { typeface: serif, fontSize: 29, color: C.navy, bold: true, align: "center" });
  text(s, "Interface", 734, 270, 396, 32, { typeface: serif, fontSize: 29, color: C.navy, bold: true, align: "center" });
  bulletList(s, ["Ampliação sob demanda via Open Library.", "Normalização dos dados e prevenção de duplicatas.", "Capas armazenadas por link."], 150, 335, 360, 135, 17, C.ink);
  bulletList(s, ["Login e painel de clubes.", "Página do clube e perfil.", "Sorteio com gerador aleatório seguro no navegador."], 734, 335, 370, 135, 17, C.ink);
}

// 16. Security
{
  const s = presentation.slides.add(); s.background.fill = C.paper;
  title(s, "Segurança e testes", "A aplicação protege dados de acesso e valida os principais fluxos", 16);
  box(s, 108, 235, 480, 308, "#F5E7DB", true);
  box(s, 692, 235, 480, 308, C.mist, true);
  text(s, "Segurança", 148, 272, 400, 32, { typeface: serif, fontSize: 29, color: C.navy, bold: true, align: "center" });
  text(s, "Testes", 732, 272, 400, 32, { typeface: serif, fontSize: 29, color: C.navy, bold: true, align: "center" });
  bulletList(s, ["Senhas com PBKDF2 e salt.", "Tokens de sessão armazenados em hash.", "Consultas SQL parametrizadas e cabeçalhos de segurança.", "Token do Skoob não é salvo."], 150, 334, 380, 164, 17);
  bulletList(s, ["API e seleção de livros.", "Conclusão e administração dos clubes.", "Integrações com Open Library e Skoob.", "Banco descartável em container."], 734, 334, 380, 164, 17);
}

// 17. Hosting
{
  const s = presentation.slides.add(); s.background.fill = C.paper;
  title(s, "Hospedagem e Docker", "A infraestrutura permite acesso remoto sem expor diretamente o servidor", 17);
  const steps = [
    ["Servidor", "Ubuntu particular"],
    ["Acesso", "SSH via Tailscale"],
    ["Execução", "Docker Compose"],
    ["Entrada", "Cloudflare Tunnel"],
  ];
  steps.forEach(([h, d], i) => {
    const x = 84 + i * 284;
    box(s, x, 265, 230, 160, i % 2 ? C.mist : "#F5E7DB", true);
    text(s, h, x + 20, 304, 190, 28, { typeface: serif, fontSize: 24, color: C.navy, bold: true, align: "center" });
    text(s, d, x + 22, 350, 186, 28, { typeface: sans, fontSize: 16, color: C.slate, align: "center" });
  });
  box(s, 174, 503, 932, 74, "#193953", true);
  text(s, "Desafio: a versão recente do Docker não funcionava no ambiente LXC. Solução: instalar uma versão anterior compatível.", 218, 526, 840, 28, { typeface: sans, fontSize: 16, color: C.cream, align: "center" });
}

// 18. Future
{
  const s = presentation.slides.add(); s.background.fill = C.paper;
  title(s, "Limitações e melhorias futuras", "O projeto já cobre o fluxo principal e mantém caminhos claros para evoluir", 18);
  const sections = [
    ["Limitações", ["Integração com Skoob baseada em API não oficial.", "Integração com Goodreads ainda não implementada."]],
    ["Funcionalidades", ["Enquetes, avaliações e competição de leitura.", "Convites por link e votação entre finalistas.", "Seleção de múltiplas categorias."]],
    ["Evolução técnica", ["Separação entre obras e edições.", "Migração para PostgreSQL.", "Integração contínua e limitação de requisições."]],
  ];
  sections.forEach(([h, list], i) => {
    const x = 84 + i * 388;
    box(s, x, 235, 340, 302, i === 1 ? C.mist : "#F5E7DB", true);
    text(s, h, x + 26, 268, 286, 32, { typeface: serif, fontSize: 26, color: C.navy, bold: true, align: "center" });
    bulletList(s, list, x + 30, 332, 276, 145, 16, C.ink);
  });
}

// 19. Thanks
{
  const s = presentation.slides.add(); s.background.fill = C.paper;
  rule(s, M, 146, 98, C.gold, 5);
  text(s, "Obrigado!", M, 215, 580, 82, { typeface: serif, fontSize: 62, color: C.navy, bold: true });
  text(s, "BookClub", M, 322, 310, 36, { typeface: sans, fontSize: 25, color: C.orange, bold: true });
  text(s, "Plataforma para clubes do livro", M, 365, 455, 34, { typeface: sans, fontSize: 20, color: C.slate });
  box(s, 760, 188, 330, 330, C.mist, true);
  text(s, "Leitura\ncompartilhada", 803, 276, 245, 95, { typeface: serif, fontSize: 41, color: C.navy, bold: true, align: "center" });
  text(s, "19", W - M - 42, 683, 42, 22, { typeface: sans, fontSize: 13, color: C.orange, bold: true, align: "right" });
}

await fs.mkdir(buildDir, { recursive: true });
await fs.mkdir(outputDir, { recursive: true });
const candidatePath = path.join(buildDir, "bookclub_clara_draft.pptx");
await (await PresentationFile.exportPptx(presentation)).save(candidatePath);

const requirements = {
  explicitTotalSlideCount: slideCount,
  requiredNativeTableOwnerSlides: [],
  requiredNativeChartOwnerSlides: [],
};
const result = await finalizePresentation({
  ...requirements,
  workspaceDir,
  candidatePath,
  finalPath,
  pythonExecutable: runtimePython,
  integrityValidatorPath: path.join(skillDir, "container_tools/inspect_presentation_package_integrity.py"),
  layoutValidatorPath: path.join(skillDir, "container_tools/inspect_presentation_layout_geometry.py"),
  layoutArgs: ["--expected-slide-size-emu", "12192000,6858000", "--validate-bullet-geometry", "--validate-heading-fit"],
  fontPolicy: { basis: "design", families: [serif, sans] },
  verifyArtifactToolImport: true,
  receiptPath: path.join(buildDir, "bookclub_apresentacao_2026_clara.validation.json"),
});

console.log(JSON.stringify({ finalPath, result }, null, 2));
