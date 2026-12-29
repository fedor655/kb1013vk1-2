/* lcd.js : the glass of the game: the coloured print and the 72 figures
   drawLcd(svg, art, names) -> { set(i, shade), el }     i = (common - 1) * 36 + pad * 4 + bit, shade 0..1; art = { seg: name of the electrode -> outline, print: [[ink, outline], ...] } */
function drawLcd(svg, art, names) {
  "use strict";
  const NS = "http://www.w3.org/2000/svg", A = art || window.ART, SEG = names || window.NAMES.seg, E = (tag, at, parent) => { const e = document.createElementNS(NS, tag); for (const k in at) e.setAttribute(k, at[k]); parent.appendChild(e); return e; };
  svg.textContent = ""; const G = (cls, dx, dy) => E("g", { class: cls, transform: (dx || dy ? `translate(${dx} ${dy}) ` : "") + "scale(.25)" }, svg);
  /* the print lies on the front of the glass, a little above the mirror behind it: hence its soft shadow, and none under the figures */
  const PS = G("pshade", -2, 7), P = G("print", 0, 0); for (const [ink, d] of A.print) { E("path", { d, "fill-rule": "evenodd" }, PS); E("path", { d, class: ink, "fill-rule": "evenodd" }, P); }
  const sh = G("shade", 1, 4), up = G("ink", 0, 0), low = [], el = [], now = new Int16Array(72).fill(-1);
  for (const id in SEG) { const [, h, o, b] = /^H([12])\.o(\d)\.(\d)$/.exec(id), i = (h - 1) * 36 + o * 4 + +b, d = A.seg[id] || ""; low[i] = E("path", { d, "fill-rule": "evenodd" }, sh); el[i] = E("path", { d, "fill-rule": "evenodd" }, up); el[i].dataset.i = i; E("title", {}, el[i]).textContent = SEG[id]; }
  return { el, set(i, v) { const q = Math.round(v * 24); if (q === now[i]) return; now[i] = q; el[i].style.opacity = (.022 + .938 * q / 24).toFixed(3); low[i].style.opacity = (.2 * q / 24).toFixed(3); } };
}
