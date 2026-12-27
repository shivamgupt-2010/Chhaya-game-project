#!/usr/bin/env node
// Minimal CDP driver: launches Chromium (software WebGL), loads preview URL, takes screenshots
// via window.__setShot(name), collects console errors.
// usage: node pipeline/shot.mjs <url> <outDir> <shotA,shotB,...> [width] [height] [timeoutSec]
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';

const url = process.argv[2];
const outDir = process.argv[3];
const shots = (process.argv[4] || '').split(',').filter(Boolean);
const W = parseInt(process.argv[5] || '960', 10);
const H = parseInt(process.argv[6] || '540', 10);
const TIMEOUT = parseFloat(process.argv[7] || '150') * 1000;
const PORT = 9333 + Math.floor(Math.random() * 200);
const CHROME = process.env.CHROME_BIN || 'chromium-browser';
const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'dh-chr-'));
fs.mkdirSync(outDir, { recursive: true });

const args = [
  '--headless=new', '--no-sandbox', '--hide-scrollbars', '--mute-audio',
  `--remote-debugging-port=${PORT}`, `--user-data-dir=${profile}`,
  `--window-size=${W},${H}`, '--force-device-scale-factor=1',
  ...(process.env.SHOT_FLAGS ? process.env.SHOT_FLAGS.split(' ') : ['--disable-gpu', '--enable-unsafe-swiftshader']),
  '--disable-dev-shm-usage', '--disable-background-timer-throttling', '--disable-renderer-backgrounding',
  'about:blank'
];
const chrome = spawn(CHROME, args, { stdio: ['ignore', 'ignore', 'pipe'] });
let chromeErr = '';
chrome.stderr.on('data', d => { chromeErr += d.toString(); });
const sleep = ms => new Promise(r => setTimeout(r, ms));

async function waitVersion() {
  for (let i = 0; i < 150; i++) {
    try {
      const r = await fetch(`http://127.0.0.1:${PORT}/json/version`);
      if (r.ok) return await r.json();
    } catch {}
    await sleep(200);
  }
  throw new Error('chrome devtools not reachable\n' + chromeErr.slice(-800));
}

let ws, msgId = 0;
const pending = new Map();
const logs = [];
function send(method, params = {}, sessionId) {
  const id = ++msgId;
  return new Promise((res, rej) => {
    pending.set(id, { res, rej });
    ws.send(JSON.stringify({ id, method, params, sessionId }));
  });
}
async function main() {
  const ver = await waitVersion();
  ws = new WebSocket(ver.webSocketDebuggerUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
  ws.onmessage = ev => {
    const m = JSON.parse(ev.data);
    if (m.id && pending.has(m.id)) {
      const { res, rej } = pending.get(m.id); pending.delete(m.id);
      m.error ? rej(new Error(JSON.stringify(m.error))) : res(m.result);
    } else if (m.method === 'Runtime.consoleAPICalled') {
      const txt = m.params.args.map(a => a.value !== undefined ? String(a.value) : (a.description || a.type)).join(' ');
      if (!/^\[three\]/.test(txt)) logs.push(`[console.${m.params.type}] ${txt}`);
    } else if (m.method === 'Runtime.exceptionThrown') {
      const d = m.params.exceptionDetails;
      logs.push(`[EXCEPTION] ${d.text} ${d.exception?.description || ''} @${d.url || ''}:${d.lineNumber}`);
    } else if (m.method === 'Log.entryAdded') {
      const e = m.params.entry;
      if (e.level === 'error') logs.push(`[log.error] ${e.text} ${e.url || ''}`);
    }
  };
  const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
  const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
  const S = (m, p) => send(m, p, sessionId);
  await S('Runtime.enable'); await S('Page.enable'); await S('Log.enable');
  await S('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false });
  await S('Page.navigate', { url });
  const t0 = Date.now();
  const evalJS = async (expr) => {
    const r = await S('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true });
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.text + ' ' + (r.exceptionDetails.exception?.description || ''));
    return r.result?.value;
  };
  // wait app ready
  let ready = false;
  while (Date.now() - t0 < TIMEOUT) {
    try { if (await evalJS('window.__APP_READY === true')) { ready = true; break; } } catch {}
    await sleep(400);
  }
  if (!ready) {
    console.log('APP NOT READY after', ((Date.now() - t0) / 1000).toFixed(0), 's');
    try { console.log('status:', await evalJS('window.__STATUS || ""')); } catch {}
  } else console.log('app ready in', ((Date.now() - t0) / 1000).toFixed(1), 's');
  const list = shots.length ? shots : ['default'];
  for (const name of list) {
    const t1 = Date.now();
    try {
      if (name !== 'default') {
        await evalJS(`window.__setShot(${JSON.stringify(name)})`);
        // wait until shot rendered
        for (let i = 0; i < Math.ceil(TIMEOUT / 500); i++) {
          const r = await evalJS('window.__SHOT_READY === true');
          if (r) break;
          await sleep(500);
        }
      }
      await sleep(250);
      const dataUrl = await evalJS("document.querySelector('canvas').toDataURL('image/jpeg', 0.9)");
      if (dataUrl && dataUrl.startsWith('data:image')) {
        fs.writeFileSync(path.join(outDir, name + '.jpg'), Buffer.from(dataUrl.split(',')[1], 'base64'));
      } else {
        const shot = await S('Page.captureScreenshot', { format: 'jpeg', quality: 86 });
        fs.writeFileSync(path.join(outDir, name + '.jpg'), Buffer.from(shot.data, 'base64'));
      }
      const p = path.join(outDir, name + '.jpg');
      console.log(`shot ${name} -> ${p} (${((Date.now() - t1) / 1000).toFixed(1)}s)`);
    } catch (e) {
      console.log(`shot ${name} FAILED: ${e.message}`);
    }
  }
  const info = await evalJS('window.__PERF ? JSON.stringify(window.__PERF()) : ""').catch(() => '');
  if (info) console.log('perf:', info);
  if (logs.length) {
    console.log('--- browser log (' + logs.length + ') ---');
    console.log(logs.slice(0, 40).join('\n'));
  }
  const ce = chromeErr.split('\n').filter(l => /gpu|GL|webgl|context|lost|swift|shader|ERROR/i.test(l) && !/crashpad|cpufreq/.test(l)).slice(-8);
  if (ce.length) console.log('--- chrome stderr ---\n' + ce.join('\n'));
  try { await S('Browser.close'); } catch {}
}
main().catch(e => { console.log('DRIVER ERROR', e.message); }).finally(async () => {
  await sleep(300);
  try { chrome.kill('SIGKILL'); } catch {}
  try { fs.rmSync(profile, { recursive: true, force: true }); } catch {}
  process.exit(0);
});
