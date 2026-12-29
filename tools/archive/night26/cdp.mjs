// drives a separate headless Edge without attaching the script debugger: node cdp.mjs URL WxH[@dpr][m] step step ...
// steps: wait:ms   js:expr   shot:file   click:selector   down:selector   up:selector   scroll:y
import { spawn } from "node:child_process"; import { mkdtempSync, writeFileSync, rmSync } from "node:fs"; import { join } from "node:path";
const [url, dim, ...steps] = process.argv.slice(2), base = process.env.CDPDIR, dir = mkdtempSync(join(base, "e")), port = 9300 + Math.floor(Math.random() * 500);
const [, w, h, r, m] = dim.match(/(\d+)x(\d+)(?:@([\d.]+))?(m?)/), sleep = t => new Promise(f => setTimeout(f, t));
const br = spawn("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe", ["--headless=new", `--user-data-dir=${dir}`, "--no-first-run", `--remote-debugging-port=${port}`, "--use-angle=d3d11", "--autoplay-policy=no-user-gesture-required", "--mute-audio", `--window-size=${w},${h}`, "about:blank"], { stdio: "ignore" });
let tabs; for (let i = 0; i < 60; i++) { try { tabs = await (await fetch(`http://127.0.0.1:${port}/json`)).json(); if (tabs.some(t => t.type === "page")) break; } catch { } await sleep(250); }
const ws = new WebSocket(tabs.find(t => t.type === "page").webSocketDebuggerUrl); await new Promise(f => ws.onopen = f); let id = 0; const wait = new Map();
ws.onmessage = e => { const o = JSON.parse(e.data); if (o.id) { wait.get(o.id)(o); wait.delete(o.id); } else if (o.method === "Log.entryAdded") console.log("LOG", o.params.entry.level, o.params.entry.text.slice(0, 300)); };
const send = (method, params = {}) => new Promise(f => { wait.set(++id, f); ws.send(JSON.stringify({ id, method, params })); });
const js = async x => { const o = await send("Runtime.evaluate", { expression: x, awaitPromise: true, returnByValue: true }); return o.result.exceptionDetails ? "ERROR " + JSON.stringify(o.result.exceptionDetails.exception?.description || o.result.exceptionDetails.text).slice(0, 500) : o.result.result.value; };
await send("Log.enable"); await send("Emulation.setDeviceMetricsOverride", { width: +w, height: +h, deviceScaleFactor: +(r || 1), mobile: !!m }); if (m) await send("Emulation.setTouchEmulationEnabled", { enabled: true });
await send("Page.navigate", { url }); const mid = async s => js(`(()=>{const r=document.querySelector(${JSON.stringify(s)}).getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()`);
for (const s of steps) {
  const k = s.indexOf(":"), op = s.slice(0, k), a = s.slice(k + 1);
  if (op === "wait") await sleep(+a); else if (op === "js") console.log(JSON.stringify(await js(a))); else if (op === "file") await js((await import("node:fs")).readFileSync(a, "utf8")); else if (op === "key") { const [k, ms] = a.split(","); await send("Input.dispatchKeyEvent", { type: "keyDown", code: k, key: k }); await sleep(+(ms || 60)); await send("Input.dispatchKeyEvent", { type: "keyUp", code: k, key: k }); }
  else if (op === "shot") { const o = await send("Page.captureScreenshot", { format: a.endsWith("jpg") ? "jpeg" : "png", ...(a.endsWith("jpg") ? { quality: 86 } : {}) }); writeFileSync(a, Buffer.from(o.result.data, "base64")); }
  else if (op === "scroll") await js(`scrollTo(0, ${a})`);
  else { const [x, y] = await mid(a); if (op === "click" || op === "down") await send("Input.dispatchMouseEvent", { type: "mousePressed", x, y, button: "left", clickCount: 1 }); if (op === "click") await sleep(120); if (op === "click" || op === "up") await send("Input.dispatchMouseEvent", { type: "mouseReleased", x, y, button: "left", clickCount: 1 }); }
}
await send("Browser.close"); await sleep(600); try { br.kill(); } catch { } try { rmSync(dir, { recursive: true, force: true }); } catch { } process.exit(0);
