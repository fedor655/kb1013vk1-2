// eggs5: a caught egg may move the score in two steps (9 -> 0 -> 10); the changes around the catch are added up
// follows every egg on the screen of the program model while somebody hammers the red buttons; reports every egg that goes away without a reason
const fs = require("fs"), P = "D:/kb1013vk1-2/"; const { Machine, HZ } = require(P + "emulator/sm5a_core.js"); const rom = fs.readFileSync(P + "chip/rom/kb1013vk1-2_rom.bin");
const ix = id => { const [, h, o, b] = /^H(\d)\.o(\d)\.(\d)$/.exec(id); return (o * 2 + (h - 1)) * 4 + +b; };
const LANE = { lu: ["H2.o3.0", "H1.o3.0", "H1.o3.1", "H2.o3.1", "H2.o3.2"], ld: ["H1.o3.2", "H1.o3.3", "H2.o3.3", "H2.o2.0", "H1.o2.0"], ru: ["H2.o7.0", "H2.o8.3", "H1.o8.3", "H1.o8.2", "H2.o8.2"], rd: ["H1.o8.1", "H2.o8.1", "H1.o8.0", "H2.o8.0", "H2.o0.3"] }; const L = {}; for (const k in LANE) L[k] = LANE[k].map(ix);
const broken = [ix("H1.o2.3"), ix("H2.o0.0")], miss = ["H2.o6.0", "H2.o4.1", "H2.o4.0"].map(ix);
let seed = +process.argv[2] || 1; const rnd = () => { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return seed / 0x7fffffff; };
const secs = +process.argv[3] || 600, game = process.argv[4] || "gamea", style = process.argv[5] || "mash"; const m = new Machine(rom), c = m.cpu; const run = ms => m.run(Math.round(ms * HZ / 1000));
run(800); c.press("time", 1); run(150); c.press("time", 0); run(400); c.press(game, 1); run(200); c.press(game, 0); run(100);
const st = { moved: 0, caught: 0, dropped: 0, odd: 0, eggs: 0 }; const odd = []; let held = null, next = 0, t = 0, pic = Array.from(m.visible), wait = []; const dg = v => v > 9 ? 0 : v; const score = () => dg(c.ram[5]) * 100 + dg(c.ram[6]) * 10 + dg(c.ram[7]), misses = () => c.ram[0x2a]; let hist = []; let sc = score(), ms = misses(), restarts = 0;
let brokeAt = -1e9, prevBroke = -1e9; const keys = ["lu", "ld", "ru", "rd"];
while (t < secs * 1000) {
  if (t >= next) {
    if (held) { c.press(held, 0); held = null; next = t + 20 + rnd() * 60; }
    else { let k = keys[rnd() * 4 | 0]; if (style === "bot" || (style === "mix" && rnd() < .6)) { let far = -1; for (const q in L) L[q].forEach((i, n) => { if (pic[i] && n > far) { far = n; k = q; } }); } held = k; c.press(k, 1); next = t + 30 + rnd() * 120; }
  }
  run(4); t += 4; const now = Array.from(m.visible), s2 = score(), m2 = misses(); if (s2 !== sc || m2 !== ms) hist.push([t, s2 - sc, m2 - ms]); if (hist.length > 40) hist.shift(); sc = s2; ms = m2;
  for (const q in L) L[q].forEach((i, n) => { if (pic[i] && !now[i]) wait.push({ t, q, n, held }); if (!pic[i] && now[i] && n === 0) st.eggs++; });
  for (const i of broken) if (now[i] && !pic[i]) { brokeAt = t; if (t - prevBroke > 1000) st.misses = (st.misses || 0) + 1; prevBroke = t; }
  pic = now;
  wait = wait.filter(w => {
    if (w.n < 4 && now[L[w.q][w.n + 1]]) { st.moved++; return false; }
    if (now[L[w.q][w.n]]) { w.back = t - w.t; st.blink = (st.blink || 0) + 1; (st.len = st.len || {})[w.back] = (st.len[w.back] || 0) + 1; return false; }
    if (t - w.t < 300) return true;
    if (w.n === 4 && hist.reduce((q, h) => h[0] >= w.t - 250 && h[0] <= w.t + 250 ? q + h[1] : q, 0) === 1) { st.caught++; return false; }
    
    if (Math.abs(w.t - brokeAt) < 500) { w.n === 4 && Math.abs(w.t - brokeAt) < 60 ? st.dropped++ : (st.cleared = (st.cleared || 0) + 1); return false; } if (c.ram[0x39] & 4) { st.odd++; odd.push(["odd", w.t, w.q, w.n + 1, w.held, "score", sc, "miss", ms, hist.slice(-3)]); } return false;
  });
  if (!(c.ram[0x39] & 4)) { restarts++; run(1500); t += 1500; c.press(game, 1); run(200); c.press(game, 0); run(100); t += 300; pic = Array.from(m.visible); wait = []; sc = score(); ms = misses(); }
}
console.log(game, style, "seed", process.argv[2], st, "games", restarts + 1, "score now", sc); console.log(odd.slice(0, 12).map(o => JSON.stringify(o)).join("\n"));
