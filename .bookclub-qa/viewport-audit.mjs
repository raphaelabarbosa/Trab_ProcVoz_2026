import { spawn } from 'node:child_process';
import { writeFile } from 'node:fs/promises';
import { pathToFileURL } from 'node:url';
import path from 'node:path';

const repo = process.cwd();
const qa = path.join(repo, '.bookclub-qa');
const edge = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe';
const port = 9237;
const child = spawn(edge, [
  '--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check',
  `--user-data-dir=${path.join(qa, 'edge-cdp-audit')}`,
  `--remote-debugging-port=${port}`, '--remote-allow-origins=*',
  '--window-size=1440,1000', 'about:blank'
], { stdio: 'ignore' });

function delay(ms) { return new Promise(resolve => setTimeout(resolve, ms)); }

async function getPage() {
  for (let i = 0; i < 75; i++) {
    try {
      const res = await fetch(`http://127.0.0.1:${port}/json/new?about:blank`, { method: 'PUT' });
      if (res.ok) return await res.json();
    } catch { /* Browser starting */ }
    await delay(200);
  }
  throw Error('Não foi possível conectar ao Edge DevTools na porta ' + port);
}

function connect(url) {
  const ws = new WebSocket(url);
  const pending = new Map();
  let id = 0;
  ws.onmessage = event => {
    const msg = JSON.parse(event.data);
    if (!msg.id) return;
    const job = pending.get(msg.id);
    if (!job) return;
    pending.delete(msg.id);
    if (msg.error) job.reject(Error(JSON.stringify(msg.error)));
    else job.resolve(msg.result);
  };
  const ready = new Promise((resolve, reject) => {
    ws.onopen = resolve;
    ws.onerror = reject;
  });
  return {
    ready,
    async send(method, params = {}) {
      await ready;
      const ticket = ++id;
      return await new Promise((resolve, reject) => {
        pending.set(ticket, { resolve, reject });
        ws.send(JSON.stringify({ id: ticket, method, params }));
      });
    },
    close: () => ws.close()
  };
}

const metrics = `(() => {
  const viewport = document.documentElement.clientWidth;
  const nodes = [...document.querySelectorAll('body *')];
  const offscreen = nodes.map(el => {
    const rect = el.getBoundingClientRect();
    const css = getComputedStyle(el);
    return { node: el.tagName.toLowerCase(), class: typeof el.className === 'string' ? el.className.slice(0,80) : '',
      width: Math.round(rect.width), left: Math.round(rect.left), right: Math.round(rect.right),
      position: css.position, display: css.display };
  }).filter(x => x.display !== 'none' && x.position !== 'fixed' && (x.right > viewport + 2 || x.left < -2));
  return { viewport: innerWidth, client: viewport, scrollWidth: document.documentElement.scrollWidth,
    bodyScrollWidth: document.body.scrollWidth, outerWidth, media650: matchMedia('(max-width: 650px)').matches,
    violations: offscreen.slice(0,12) };
})()`;

try {
  const page = await getPage();
  const cdp = connect(page.webSocketDebuggerUrl);
  await cdp.send('Page.enable');
  await cdp.send('Runtime.enable');
  for (const [file, width, height] of [
    ['auth', 375, 900], ['auth', 390, 844], ['auth', 320, 740],
    ['dashboard', 375, 900], ['dashboard', 390, 844], ['dashboard', 1440, 960],
    ['explore', 320, 740], ['explore', 375, 900], ['explore', 1440, 960],
    ['profile', 320, 740], ['profile', 375, 900], ['profile', 1440, 960],
    ['group', 320, 740], ['group', 375, 900], ['group', 1440, 960],
    ['modal', 375, 900],
  ]) {
    await cdp.send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: true });
    await cdp.send('Page.navigate', { url: pathToFileURL(path.join(qa, `${file}.html`)).href });
    await delay(1100);
    await cdp.send('Runtime.evaluate', { expression: 'document.fonts.ready', awaitPromise: true });
    const result = await cdp.send('Runtime.evaluate', { expression: metrics, returnByValue: true });
    const screenshot = await cdp.send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: false, fromSurface: true });
    const dest = path.join(qa, `${file}-${width}-cdp.png`);
    await writeFile(dest, Buffer.from(screenshot.data, 'base64'));
    console.log(JSON.stringify({ file, width, height, screenshot: dest, ...result.result.value }));
  }
  cdp.close();
} finally {
  child.kill();
}
