"""axis2.py : direction of the current of every elongated window from the nets of the diffusion pieces beyond its sides (gnetD of the build in chip_netlist.json) -> out/axis.json [[x, y, type, "v"|"h"], ...]"""
import json, numpy as np, collections
nl = json.load(open("chip_netlist.json")); T = nl["transistors"]; g = np.load("gnetD.npy", mmap_mode="r"); H, W = g.shape; out = []; cnt = collections.Counter(); un = collections.Counter(); ex = []
def votes(x0, y0, x1, y1):
    x0, y0, x1, y1 = max(0, int(round(x0))), max(0, int(round(y0))), min(W, int(round(x1))), min(H, int(round(y1)))
    if x1 <= x0 or y1 <= y0: return {}
    q = np.asarray(g[y0:y1, x0:x1]).ravel(); q = q[q >= 0]; u, c = np.unique(q, return_counts=True); return dict(zip(u.tolist(), c.tolist()))
for t in T:
    w, h, a = t["win"] or (5, 7, 30)
    if t["tile"] == "ROM" or max(w, h) < 2 * min(w, h) or max(w, h) < 10: continue
    x, y = t["x"], t["y"]; cx = max(1.5, .25 * w); cy = max(1.5, .25 * h); S = dict(u=votes(x - cx, y - h / 2 - 12, x + cx, y - h / 2 - 2), d=votes(x - cx, y + h / 2 + 2, x + cx, y + h / 2 + 12), l=votes(x - w / 2 - 12, y - cy, x - w / 2 - 2, y + cy), r=votes(x + w / 2 + 2, y - cy, x + w / 2 + 12, y + cy)); s, d = t["s"], t["d"]
    f = lambda a_, b_: max(min(S[a_].get(s, 0), S[b_].get(d, 0)), min(S[a_].get(d, 0), S[b_].get(s, 0))); part = lambda a_, b_: sum(S[k].get(s, 0) + S[k].get(d, 0) for k in (a_, b_))
    v, k = f("u", "d"), f("l", "r"); ax = "v" if v > k else "h" if k > v else ("v" if part("u", "d") > part("l", "r") else "h" if part("l", "r") > part("u", "d") else None)
    c = (t["tile"] if t["tile"] in ("RAM", "ROMT", "IRT", "CINV", "manual") else "x", t["type"], (w // 4 * 4, h // 4 * 4), t["orient"], ax); cnt[c] += 1
    if ax: out.append([x, y, t["type"], ax])
    if ax and ax != t["orient"]: ex.append((t["tile"], t["type"], x, y, t["win"], t["orient"], ax, v, k))
for c, n in sorted(cnt.items(), key=lambda q: (q[0][0], -q[1])):
    if n >= 4 or c[3] != c[4]: print(n, c)
print("other axis than in the netlist:", collections.Counter(e[0] if e[0] == "RAM" else "x" for e in ex)); [print("  ", e) for e in ex if e[0] != "RAM"][:0]; json.dump(out, open("../out/axis.json", "w"))
