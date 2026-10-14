const API = "/api/v1";

// Páginas estáticas: o id do clube vem da URL (clube.html?id=3)
const urlId = new URLSearchParams(location.search).get("id");
if (urlId) document.body.dataset.clubId = urlId;
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];

// Troca {campo} pelo valor do item ou do <body data-...>
const fillStr = (str, item = {}) =>
  str.replace(/\{(\w+)\}/g, (_, k) => item[k] ?? document.body.dataset[k] ?? "");

function showAlert(text, type = "error") {
  const box = $("#alert");
  box.textContent = text;
  box.className = `alert ${type}`;
  box.hidden = false;
}

async function api(method, path, body) {
  const res = await fetch(API + path, {
    method,
    credentials: "same-origin",
    headers: body ? { "Content-Type": "application/json" } : {},
    body: body ? JSON.stringify(body) : undefined,
  });
  const onAuthPage = /^\/(login|cadastro)/.test(location.pathname);
  if (res.status === 401 && !onAuthPage) {
    location.href = "/login.html";
    throw new Error("Faça login para continuar.");
  }
  const data = res.status === 204 ? null : await res.json().catch(() => null);
  if (!res.ok) {
    const detail = data?.detail;
    const err = new Error(typeof detail === "string" ? detail : `Erro ${res.status}`);
    err.status = res.status;
    throw err;
  }
  return data;
}

// Preenche data-text / data-href / data-action com os campos do item
function bind(root, item) {
  [root, ...$$("*", root)].forEach((el) => {
    const d = el.dataset;
    if (d.text) el.textContent = item[d.text] ?? "";
    if (d.href) el.href = fillStr(d.href, item);
    if (d.action) d.action = fillStr(d.action, item);
  });
}

// data-src: busca na API. Com <template> repete por item; com data-one preenche o próprio bloco.
async function hydrate(el) {
  const query = el.dataset.query ? `?${el.dataset.query}` : "";
  try {
    const data = await api("GET", fillStr(el.dataset.src) + query);
    const tpl = $("template", el);
    if (tpl) {
      $$(":scope > [data-gen]", el).forEach((n) => n.remove());
      const items = Array.isArray(data) ? data : data?.items ?? [];
      items.forEach((item) => {
        const node = tpl.content.firstElementChild.cloneNode(true);
        node.dataset.gen = "1";
        bind(node, item);
        el.append(node);
      });
      el.classList.toggle("is-empty", items.length === 0);
    } else {
      bind(el, data ?? {});
      el.classList.remove("is-empty");
    }
  } catch (err) {
    if (err.status === 404) el.classList.add("is-empty");
    else showAlert(err.message);
  }
}

document.addEventListener("click", async (e) => {
  const btn = e.target.closest("[data-action]");
  if (!btn) return;
  if (btn.dataset.confirm && !confirm(btn.dataset.confirm)) return;
  const [method, ...path] = fillStr(btn.dataset.action).split(" ");
  try {
    const body = btn.dataset.body ? JSON.parse(btn.dataset.body) : undefined;
    await api(method, path.join(" "), body);
    btn.dataset.redirect ? (location.href = btn.dataset.redirect) : location.reload();
  } catch (err) {
    showAlert(err.message);
  }
});

document.addEventListener("submit", async (e) => {
  const form = e.target;
  if (form.dataset.filter) {
    e.preventDefault();
    const target = $(form.dataset.filter);
    const pairs = [...new FormData(form)].filter(([, v]) => v);
    target.dataset.query = new URLSearchParams(pairs).toString();
    hydrate(target);
    return;
  }
  if (!form.dataset.api) return;
  e.preventDefault();
  try {
    await api(form.dataset.method || "POST", fillStr(form.dataset.api), Object.fromEntries(new FormData(form)));
    form.dataset.redirect ? (location.href = fillStr(form.dataset.redirect)) : location.reload();
  } catch (err) {
    showAlert(err.message);
  }
});

$$("[data-src]").forEach(hydrate);
