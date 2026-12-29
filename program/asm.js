#!/usr/bin/env node
/* asm.js : ассемблер для КБ1013ВК1-2 (родственник Sharp SM5A).  Нужен только Node.
     node asm.js lovi.asm rom.bin [lovi.lst]        текст -> 1856 байт (и листинг)
     const { assemble } = require("./asm.js");      assemble(text) -> { ok, rom, listing, errors, warnings, labels, cells, code, pages }

   Чем этот процессор неудобен и что ассемблер берёт на себя
   - Счётчик шагов ходит по странице не подряд, а в порядке сдвигового регистра: 00 20 30 38 3C 3E 1F ...  Команды раскладываются в этом порядке сами.
     На странице 63 места, место 3F недостижимо.
   - Память программ — 29 страниц.  Программа пишется кусками (.part); каждый кусок целиком ложится на одну страницу, на какую именно — решает ассемблер.
   - Переход TR живёт внутри страницы, дальний переход — пара SSR + TR.  За это отвечает команда GO; вызов подпрограммы — CALL (один байт, если она на странице 16).
   - Пропуск на кристалле убирает только один байт.  Если за проверкой стоит команда из двух байт, это ошибка, и ассемблер о ней скажет.
   - Байт 65 (IDIV) сбрасывает делитель секунды, даже когда команда пропущена и даже когда это вторая половина LBL.  За этим ассемблер тоже следит.

   Язык
     ; комментарий            метка:            ИМЯ = выражение
     .cell имя банк.цифра     ячейка памяти: банк 0-4, цифра 0-C.  У банка 4 есть ещё номера 5, 6, 7: SBM ведёт из банка 2 в 6, RBM — обратно из 6 в 2
     .part имя [слова]        новый кусок.  Слова: page=N — на этой странице; fast — на странице 16; hi — в верхней половине (страницы 17-28)
     .org                     (в куске с page=N) кусок начинается с места 00
     AT ячейка                поставить B на ячейку: LB, если дотягивается (1 байт), иначе LBL (2 байта)
     COUNT число              BL = число: им удобно считать круги (память при этом не нужна)
     GO метка                 дальний переход (SSR + TR, между половинами ещё COMCB)
     CALL метка               вызов подпрограммы
     JS метка                 дальний переход внутри подпрограммы (TRS в подпрограмме: та же четвёрка страниц, места 0-F)
     КОМАНДА!                 автор ручается: здесь пропуска не будет (за такой командой можно ставить длинную)
     @ячейка                  после команды: в этот миг B стоит на этой ячейке (@a|b — на одной из них).  На код не влияет, проверяется на модели */
"use strict";
const SIZE = 1856, PAGES = 29, ROOM = 63, FAST = 16;
const lfsr = pl => ((pl >> 1 ^ pl) & 1 ? 0 : 0x20) | (pl >> 1 & 0x1f);
const RING = [0]; while (RING.length < ROOM) RING.push(lfsr(RING[RING.length - 1]));
const POS = new Map(RING.map((p, i) => [p, i]));

/* команды: код, вид аргумента, может ли пропустить следующую */
const OPS = {
  SKIP: [0x00], ATR: [0x01], SBM: [0x02], ATBP: [0x03], ADD: [0x08], ADDC: [0x09, "", 1], COMA: [0x0a], EXBLA: [0x0b],
  RM: [0x04, "bit"], SM: [0x0c, "bit"], EXC: [0x10, "bit"], EXCI: [0x14, "bit", 1], LDA: [0x18, "bit"], EXCD: [0x1c, "bit", 1],
  LAX: [0x20, "nib"], ADX: [0x30, "nib", 1], LB: [0x40, "lb"],
  TAL: [0x50, "", 1], TB: [0x51, "", 1], TC: [0x52, "", 1], TAM: [0x53, "", 1], TM: [0x54, "bit", 1], TIS: [0x58, "", 1], PTW: [0x59], TA0: [0x5a, "", 1], TABL: [0x5b, "", 1], TW: [0x5c], DTW: [0x5d],
  COMCN: [0x60], PDTW: [0x61], WR: [0x62], WS: [0x63], INCB: [0x64, "", 1], IDIV: [0x65], RC: [0x66], SC: [0x67], RMF: [0x68], SMF: [0x69], KTA: [0x6a], RBM: [0x6b], DECB: [0x6c, "", 1], COMCB: [0x6d], RTN: [0x6e], RTNS: [0x6f],
  SSR: [0x70, "page"], TR: [0x80, "tr"], TRS: [0xc0, "trs"],
  LBL: [0x5f, "cell"], COUNT: [0x5f, "count"], CEND: [0x5e, "two", 0, 0x00], DTA: [0x5e, "two", 0, 0x04],
  AT: [0, "at"], GO: [0, "go"], CALL: [0, "call"], JS: [0xc0, "js"]
};
const hex = (v, n = 2) => v.toString(16).toUpperCase().padStart(n, "0");
const place = a => `${a >> 6}.${hex(a & 63)}`;

const IDIV65 = "LBL 6.5 нельзя: второй байт 65 кристалл принимает ещё и за IDIV и сбрасывает делитель секунды.  Возьми другую цифру или номер банка 4, 5, 7";

/* похожее слово для подсказки */
function near(word, list) {
  const d = (a, b) => { const m = [Array.from({ length: b.length + 1 }, (_, i) => i)]; for (let i = 1; i <= a.length; i++) { m[i] = [i]; for (let j = 1; j <= b.length; j++) { m[i][j] = Math.min(m[i - 1][j] + 1, m[i][j - 1] + 1, m[i - 1][j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1)); if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) m[i][j] = Math.min(m[i][j], m[i - 2][j - 2] + 1); } } return m[a.length][b.length]; };
  const q = [...list].map(w => [d(word.toLowerCase(), w.toLowerCase()), w]).sort((a, b) => a[0] - b[0]), l = q.filter(e => e[0] === q[0][0] && e[0] <= Math.max(1, word.length >> 1)).slice(0, 3).map(e => e[1]);
  return l.length ? ` Может быть, ${l.join(" или ")}?` : "";
}

function assemble(text, opt = {}) {
  const src = text.split(/\r?\n/), errors = [], warnings = [], consts = new Map(), cells = new Map(), labels = new Map(), parts = []; let part = null;
  const say = (list, n, msg) => { if (list.length < 40) list.push({ line: n + 1, msg, text: (src[n] || "").trim() }); }, err = (n, msg) => say(errors, n, msg), warn = (n, msg) => say(warnings, n, msg);

  /* ---------------------------------------------------------------- выражения: числа, имена, + - * / % ( ) */
  function value(s, n) {
    const t = s.match(/0x[0-9a-f]+|\d+|[\p{L}_][\p{L}\p{N}_]*|[-+*/%()]/giu) || []; let i = 0; if (t.join("") !== s.replace(/\s+/g, "")) { err(n, `не понимаю выражение «${s}»`); return 0; }
    const atom = () => { const q = t[i++]; if (q === undefined) throw "выражение оборвалось"; if (q === "(") { const v = sum(); if (t[i++] !== ")") throw "не хватает скобки )"; return v; } if (q === "-") return -atom(); if (/^0x/i.test(q)) return parseInt(q, 16); if (/^\d/.test(q)) return +q; if (consts.has(q)) return consts.get(q); throw `нет такой постоянной: ${q}.${near(q, consts.keys())}`; };
    const mul = () => { let v = atom(); while (t[i] === "*" || t[i] === "/" || t[i] === "%") { const o = t[i++], w = atom(); v = o === "*" ? v * w : o === "/" ? Math.floor(v / w) : v % w; } return v; };
    const sum = () => { let v = mul(); while (t[i] === "+" || t[i] === "-") v = t[i++] === "+" ? v + mul() : v - mul(); return v; };
    try { const v = sum(); if (i < t.length) throw `лишнее в выражении: ${t[i]}`; return v; } catch (e) { err(n, String(e)); return 0; }
  }
  const real = a => a >= 0x50 ? 0x40 | a & 15 : a;                                                // банк 4 один, а номеров у него четыре: 4, 5, 6, 7
  const nib = (s, n, max) => { const v = value(s, n); if (v < 0 || v > max) err(n, `число ${v} не помещается: здесь можно от 0 до ${max}`); return v & max; };
  const cell = (s, n) => { const m = /^([0-7])\.([0-9A-F])$/i.exec(s); if (m) return +m[1] << 4 | parseInt(m[2], 16); if (cells.has(s)) return cells.get(s); err(n, `нет такой ячейки: ${s}.${near(s, cells.keys())}`); return 0; };
  const byLB = a => a < 0x40 && [0, 9, 10, 11].includes(a & 15);                                // дотянется ли LB
  const lbCode = a => 0x40 | a >> 4 | ((a & 15) ? (a & 3) << 2 : 0);

  /* ---------------------------------------------------------------- первый проход: строки -> команды кусков */
  src.forEach((raw, n) => {
    let s = raw.replace(/;.*$/, "").trim(); if (!s) return;
    for (let m; (m = /^([\p{L}_][\p{L}\p{N}_]*)\s*:\s*/u.exec(s)); s = s.slice(m[0].length)) {
      if (!part) { err(n, `метка ${m[1]} стоит до первого куска: нужна строка .part`); return; } const had = labels.get(m[1]); if (had && had.head && had.part === part && !part.code.length) continue;          // имя куска — уже метка его начала
      if (had) { err(n, `метка ${m[1]} уже есть в строке ${had.line + 1}`); continue; } labels.set(m[1], { part, i: part.code.length, line: n, used: 0 });
    }
    if (!s) return; let m;
    if ((m = /^([\p{L}_][\p{L}\p{N}_]*)\s*=\s*(.+)$/u.exec(s))) { if (consts.has(m[1])) err(n, `постоянная ${m[1]} уже есть`); consts.set(m[1], value(m[2], n)); return; }
    const w = s.split(/\s+/);
    if (w[0][0] === ".") {
      if (w[0] === ".cell") { const q = /^([0-7])\.([0-9A-C])$/i.exec(w[2] || ""); if (!q) { err(n, `ячейка пишется как банк.цифра: банк 0-7, цифра 0-C (строк D-F на кристалле нет)`); return; } const a = +q[1] << 4 | parseInt(q[2], 16); for (const [k, v] of cells) if (real(v) === real(a) && !w.includes("same")) err(n, `ячейка ${w[2]} уже занята: ${k}.  Если так и надо, допиши same`); if (cells.has(w[1])) err(n, `ячейка ${w[1]} уже описана`); cells.set(w[1], a); return; }
      if (w[0] === ".part") { if (!w[1]) { err(n, "у куска должно быть имя"); return; } part = { name: w[1], line: n, code: [], page: -1, org: false, lo: 0, hi: 15, half: 0 }; for (const q of w.slice(2)) { const p = /^page=(\d+)$/.exec(q); if (p) { part.page = +p[1]; if (part.page >= PAGES) err(n, `страницы ${part.page} нет, последняя — ${PAGES - 1}`); } else if (q === "fast") { part.page = FAST; } else if (q === "hi") { part.lo = 17; part.hi = 28; part.half = 1; } else err(n, `не знаю слова «${q}» в .part: бывают page=N, fast, hi`); } if (part.page > 15) part.half = 1; if (labels.has(w[1])) err(n, `имя ${w[1]} уже занято меткой`); labels.set(w[1], { part, i: 0, line: n, used: 0, head: true }); parts.push(part); return; }
      if (w[0] === ".org") { if (!part || part.page < 0) err(n, ".org нужен куску с page=N"); else part.org = true; return; }
      err(n, `не знаю указания ${w[0]}.${near(w[0], [".cell", ".part", ".org"])}`); return;
    }
    if (!part) { err(n, "команда стоит до первого куска: нужна строка .part"); return; }
    let at = null; if ((m = /@(\S+)\s*$/.exec(s))) { at = m[1]; s = s.slice(0, m.index).trim(); }
    m = /^([A-Z0-9]+)(!?)\s*(.*)$/i.exec(s); const name = m ? m[1].toUpperCase() : s, op = OPS[name]; if (!op) { err(n, `не знаю команды ${name}.${near(name, Object.keys(OPS))}`); return; }
    part.code.push({ line: n, name, op, arg: m[3].trim(), sure: m[2] === "!", at });
  });

  /* ---------------------------------------------------------------- длины: от раскладки по страницам они не зависят */
  const target = c => { const l = labels.get(c.arg); if (!l) { if (!c.lost) err(c.line, c.arg ? `нет такой метки: ${c.arg}.${near(c.arg, labels.keys())}` : `команде ${c.name} нужна метка`); c.lost = true; return null; } l.used++; return l; };
  for (const p of parts) for (const c of p.code) {
    const kind = c.op[1] || "", n = c.line; if (!kind || kind === "two") { if (c.arg) err(n, `у команды ${c.name} нет аргумента, а тут «${c.arg}»`); } else if (!c.arg) { err(n, `команде ${c.name} нужен аргумент`); c.lost = true; }
    if (kind === "at" && !c.lost) { c.cell = cell(c.arg, n); c.len = byLB(c.cell) ? 1 : 2; } else if (kind === "cell" || kind === "two" || kind === "count") c.len = 2;
    else if (kind === "go") { const l = target(c); c.to = l; c.len = l && l.part.half !== p.half ? 3 : 2; if (l && l.part.page === FAST) err(n, "GO на страницу 16 нельзя: там подпрограммы"); }
    else if (kind === "call") { const l = target(c); c.to = l; c.len = l && l.part.page === FAST ? 1 : 2; if (l && l.part.page !== FAST && l.part.half !== p.half) err(n, `CALL в другую половину памяти (${l.part.name}): так нельзя, положи подпрограмму на страницу 16 (fast)`); }
    else { c.len = 1; if (["tr", "trs", "js", "page"].includes(kind) && !(kind === "page" && /^\d/.test(c.arg))) c.to = target(c); }
    if (kind === "tr" && c.to && c.to.part !== p) err(n, `TR не выходит из своего куска: ${c.arg} — в куске ${c.to.part.name}.  Возьми GO`);
  }
  for (const p of parts) { p.len = p.code.reduce((a, c) => a + c.len, 0); if (p.len > ROOM) err(p.line, `кусок ${p.name} — ${p.len} байт, а на странице 63 места.  Раздели его`); if (!p.len && !errors.length) err(p.line, `кусок ${p.name} пуст`); }

  /* ---------------------------------------------------------------- раскладка: сначала куски с назначенной страницей, потом остальные, от большого к малому, туда, где останется меньше всего */
  const free = Array(PAGES).fill(0), put = (p, pg) => { p.page = pg; p.at = free[pg]; free[pg] += p.len; };
  for (const p of parts.filter(q => q.org)) { if (free[p.page]) err(p.line, `на странице ${p.page} два куска с .org`); put(p, p.page); }
  for (const p of parts.filter(q => !q.org && q.page >= 0)) { if (free[p.page] + p.len > ROOM) err(p.line, `кусок ${p.name} (${p.len} байт) не помещается на страницу ${p.page}: там свободно ${ROOM - free[p.page]}`); put(p, p.page); }
  for (const p of parts.filter(q => q.at === undefined).sort((a, b) => b.len - a.len || a.line - b.line)) { let b = -1; for (let g = p.lo; g <= p.hi; g++) if (free[g] + p.len <= ROOM && (b < 0 || free[g] > free[b])) b = g; if (b < 0) { err(p.line, `для куска ${p.name} (${p.len} байт) нет места: свободно ${free.slice(p.lo, p.hi + 1).map((f, i) => `${p.lo + i}:${ROOM - f}`).join(" ")}`); p.page = p.lo; p.at = 0; } else put(p, b); }
  for (const p of parts) { let i = p.at; for (const c of p.code) { c.pos = i; i += c.len; } p.end = i; }
  const addr = (p, i) => p.page << 6 | RING[i % ROOM], where = l => addr(l.part, l.i < l.part.code.length ? l.part.code[l.i].pos : l.part.end);

  /* ---------------------------------------------------------------- второй проход: байты */
  const rom = new Uint8Array(SIZE), cells2 = {}, out = new Map(); out.tail = new Set();          // tail: вторые байты пар SSR + TR, они выполняются сами
   for (const [k, v] of cells) cells2[k] = v;
  for (const p of parts) for (const c of p.code) {
    const kind = c.op[1] || "", n = c.line; let b = [c.op[0]]; const t = c.to ? where(c.to) : 0;
    if (c.lost) b = Array(c.len || 1).fill(0);
    else if (kind === "bit") b = [c.op[0] | nib(c.arg, n, 3)]; else if (kind === "nib") b = [c.op[0] | nib(c.arg, n, 15)];
    else if (kind === "lb") { const a = cell(c.arg, n); if (!byLB(a)) err(n, `LB не дотягивается до ${c.arg} (${a >> 4}.${hex(a & 15, 1)}): можно только цифры 0, 9, A, B в банках 0-3.  Возьми AT или LBL`); b = [lbCode(a)]; }
    else if (kind === "cell") { const a = cell(c.arg, n); if ((a & 15) > 12) err(n, "строк D, E, F на кристалле нет"); if (a === 0x65) err(n, IDIV65); b = [0x5f, a]; }
    else if (kind === "count") b = [0x5f, nib(c.arg, n, 15)];
    else if (kind === "at") { if (c.cell === 0x65) err(n, IDIV65); b = byLB(c.cell) ? [lbCode(c.cell)] : [0x5f, c.cell]; }
    else if (kind === "two") b = [c.op[0], c.op[3]];
    else if (kind === "page") b = [0x70 | (c.to ? c.to.part.page & 15 : nib(c.arg, n, 15))];
    else if (kind === "tr") b = [0x80 | t & 63];
    else if (kind === "trs") { if (c.to.part.page !== FAST) err(n, `TRS без SSR зовёт только страницу 16, а ${c.arg} — на странице ${c.to.part.page}.  Возьми CALL`); b = [0xc0 | t & 63]; }
    else if (kind === "go") b = [...(c.len === 3 ? [0x6d] : []), 0x70 | c.to.part.page & 15, 0x80 | t & 63];
    else if (kind === "call") b = c.len === 1 ? [0xc0 | t & 63] : [0x70 | c.to.part.page & 15, 0xc0 | t & 63];
    else if (kind === "js") { if ((c.to.part.page & ~3) !== (p.page & ~3)) err(n, `JS не достаёт: ${c.arg} — на странице ${c.to.part.page}, а нужна одна четвёрка страниц с ${p.page}`); if ((t & 63) > 15) err(n, `JS попадает только на места 00-0F, а ${c.arg} стоит на ${hex(t & 63)}`); b = [0xc0 | (c.to.part.page & 3) << 4 | t & 15]; }
    c.bytes = b; c.adr = b.map((_, i) => addr(p, c.pos + i)); b.forEach((v, i) => { rom[c.adr[i]] = v; }); out.set(c.adr[0], c); if (kind === "go" || kind === "call") c.adr.slice(1).forEach(a => out.tail.add(a)); c.part = p;
    if (c.at) c.watch = c.at.split("|").map(q => real(cell(q, n)));
  }

  /* ---------------------------------------------------------------- обход: идёт ли программа туда, куда надо.  level 0 = главная программа, 1 = подпрограмма */
  if (!errors.length) {
    const seen = new Set(), rtns = new Map(), told = new Set(), once = (c, f, msg) => { const k = c.line + msg; if (!told.has(k)) { told.add(k); f(c.line, msg); } };
    const skips = c => c.op[2] === 1 && !c.sure && !(c.name === "ADX" && (c.bytes[0] & 15) === 10);
    const canRtns = a0 => { if (rtns.has(a0)) return rtns.get(a0); rtns.set(a0, false); const v = new Set(), st = [a0]; let r = false; while (st.length) { const a = st.pop(), c = out.get(a); if (!c || v.has(a)) continue; v.add(a); if (c.name === "RTNS") { r = true; continue; } if (c.name === "RTN") continue; if (c.name === "TR" || c.name === "JS") { st.push(where(c.to)); continue; } const p = c.part, q = c.pos + c.len; st.push(addr(p, q)); if (skips(c)) st.push(addr(p, q + 1)); } rtns.set(a0, r); return r; };
    const stack = [], go = (a, lv, from) => { const k = a << 1 | lv; if (!seen.has(k)) { seen.add(k); stack.push([a, lv, from]); } }; const starts = [];
    for (const p of parts) if (p.org && (p.page === 0 || p.page === 15)) starts.push(p); if (!opt.loose && !starts.some(p => p.page === 15)) warn(0, "нет куска «page=15» с .org: после включения кристалл начинает со страницы 15, места 00"); starts.forEach(p => go(addr(p, 0), 0, null));
    if (opt.loose) parts.forEach(p => go(addr(p, p.at), p.page === FAST ? 1 : 0, null));
    while (stack.length) {
      const [a, lv, from] = stack.pop(), c = out.get(a); if (!c) { once(from, err, `после этой команды программа уходит на пустое место ${place(a)}: не хватает перехода`); continue; }
      if (from && from.part !== c.part && !["TR", "GO", "CALL", "TRS", "JS"].includes(from.name)) { once(from, err, `программа вываливается из куска ${from.part.name} в кусок ${c.part.name}: не хватает перехода в конце`); continue; }
      const p = c.part, q = c.pos + c.len, nx = () => { if (q >= ROOM + p.at || q > p.end) return -1; return addr(p, q); };
      if (c.name === "RTN" || c.name === "RTNS") { if (!lv) once(c, err, `${c.name} в главной программе: возвращаться некуда`); continue; }
      if (lv && (c.name === "GO" || c.name === "SSR" || c.name === "CALL")) { once(c, err, `${c.name} внутри подпрограммы портит адрес возврата`); continue; }
      if (c.name === "TR" || c.name === "GO" || c.name === "JS") { go(where(c.to), lv, c); continue; }
      let hop = skips(c); if (c.name === "CALL" || c.name === "TRS") { if (lv) { once(c, err, "вызов внутри подпрограммы: у процессора только один адрес возврата"); continue; } go(where(c.to), 1, c); hop = canRtns(where(c.to)); }
      if (c.name === "CEND") { continue; }
      const last = q >= p.end; if (last) { once(c, err, `кусок ${p.name} кончается командой ${c.name}, а дальше ничего нет: нужен переход`); continue; } go(nx(), lv, c);
      if (hop) { const d = out.get(addr(p, q)); if (d && d.name === "IDIV") once(c, err, `${c.name} может пропустить IDIV, но кристалл сбрасывает делитель и тогда, когда IDIV пропущен.  Обойди его через TR`); if (d && d.len > 1) once(c, err, `${c.name} может пропустить следующую команду, а ${d.name} — из ${d.len} байт: пропустится только первый.  Поставь между ними TR или, если пропуска не бывает, напиши ${c.name}!`); if (d && q + 1 >= p.end) once(c, err, `пропуск после ${c.name} выводит за конец куска ${p.name}`); else if (d && d.len === 1) go(addr(p, q + 1), lv, c); }
      if (c.name === "LAX" && c.len === 1) { const d = out.get(addr(p, q)); if (d && d.name === "LAX" && ![...labels.values()].some(l => l.part === p && l.i === p.code.indexOf(d))) once(d, warn, "LAX сразу после LAX не выполняется (так устроен процессор)"); }
    }
    for (const p of parts) for (const c of p.code) if (!seen.has(c.adr[0] << 1) && !seen.has(c.adr[0] << 1 | 1)) { if (!told.has(p.name)) { told.add(p.name); warn(c.line, `сюда программа не приходит (кусок ${p.name}, место ${place(c.adr[0])})`); } }
  }

  /* ---------------------------------------------------------------- листинг */
  const L = [], names = new Map(); for (const [k, l] of labels) if (!l.head || l.i === 0) { const a = where(l); names.set(a, (names.get(a) || []).concat(k)); }
  const total = parts.reduce((a, p) => a + p.len, 0); L.push(`занято ${total} из ${PAGES * ROOM} мест`, "");
  for (let g = 0; g < PAGES; g++) { const ps = parts.filter(p => p.page === g).sort((a, b) => a.at - b.at); if (!ps.length) continue; L.push(`--- страница ${g}: занято ${free[g]} из ${ROOM}`); for (const p of ps) { L.push(`    кусок ${p.name}, ${p.len} байт`); for (const c of p.code) { for (const k of names.get(c.adr[0]) || []) if (labels.get(k).part === p && !labels.get(k).head) L.push(`          ${k}:`); L.push(`    ${place(c.adr[0]).padEnd(6)} ${c.bytes.map(b => hex(b)).join(" ").padEnd(9)} ${String(c.line + 1).padStart(5)}  ${src[c.line].replace(/^\s*([\p{L}_][\p{L}\p{N}_]*\s*:\s*)*/u, "").trimEnd()}`); } } L.push(""); }
  L.push("ячейки памяти"); for (let b = 0; b < 5; b++) L.push(`  банк ${b}: ` + Array.from({ length: 13 }, (_, d) => { const q = [...cells].filter(([, v]) => real(v) === (b << 4 | d)).map(([k]) => k); return `${hex(d, 1)}=${q.length ? q.join("/") : "-"}`; }).join("  "));
  const lab = {}; for (const [k, l] of labels) lab[k] = where(l);
  return { ok: !errors.length, rom, listing: L.join("\n") + "\n", errors, warnings, labels: lab, cells: cells2, consts: Object.fromEntries(consts), code: out, pages: free, total, parts: parts.map(p => ({ name: p.name, page: p.page, len: p.len, at: p.at })) };
}

/* сообщения для человека */
function report(r, file = "") { const f = (q, k) => q.map(e => `${file}${file ? ":" : ""}${e.line}: ${k}: ${e.msg}${e.text ? `\n        ${e.text}` : ""}`); return [...f(r.errors, "ошибка"), ...f(r.warnings, "внимание")].join("\n"); }

module.exports = { assemble, report, RING, POS, lfsr, place, SIZE };
if (require.main === module) {
  const fs = require("fs"), a = process.argv.slice(2), [inp, outp, lst] = a.includes("#") ? a.slice(0, a.indexOf("#")) : a; if (inp && !fs.existsSync(inp)) { console.log(`нет файла ${inp}`); process.exit(2); } if (!inp) { console.log("node asm.js программа.asm [rom.bin] [листинг.lst]"); process.exit(2); }
  const r = assemble(fs.readFileSync(inp, "utf8")), msg = report(r, inp); if (msg) console.log(msg); if (!r.ok) { console.log(`ошибок: ${r.errors.length}, файл не записан`); process.exit(1); }
  if (outp) fs.writeFileSync(outp, r.rom); if (lst) fs.writeFileSync(lst, r.listing);
  console.log(`готово: занято ${r.total} из ${PAGES * ROOM} мест, страницы: ${r.pages.map((v, i) => v ? `${i}:${v}` : "").filter(Boolean).join(" ")}`);
}
