"""axis.py nl.json : for every elongated window the direction of the current, judged by the colour beyond its four sides (p+ strips are blue, n+ strips green, field and the ears of the gate lilac) -> out/axis.json {id: "v"|"h"}"""
import json, sys, numpy as np, cv2, collections
nl = json.load(open(sys.argv[1])); T = nl["transistors"]; nm = np.load("full/nm.npy", mmap_mode="r"); H, W = nm.shape[:2]; out = {}; cnt = collections.Counter(); dis = []
def score(lab, ty):          # how much a patch looks like a diffusion strip of that type
    L, A, B = lab
    return (118 - B) if ty == "p" else (B - 116) + (124 - A)
def patch(x0, y0, x1, y1):
    x0, y0, x1, y1 = (int(round(v)) for v in (x0, y0, x1, y1)); x0, y0 = max(0, x0), max(0, y0)
    if x1 <= x0 or y1 <= y0: return None
    q = cv2.cvtColor(np.ascontiguousarray(nm[y0:y1, x0:x1]), cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(float); q = q[q[:, 0] >= np.percentile(q[:, 0], 40)]; return np.median(q, 0)
for t in T:
    w, h, a = t["win"] or (5, 7, 30)
    if t["tile"] in ("ROM",) or max(w, h) < 2.2 * min(w, h) or max(w, h) < 12: continue
    x, y = t["x"], t["y"]; cx = max(2, .3 * w); cy = max(2, .3 * h); s = {}
    for k, r in dict(u=(x - cx, y - h / 2 - 11, x + cx, y - h / 2 - 4), d=(x - cx, y + h / 2 + 4, x + cx, y + h / 2 + 11), l=(x - w / 2 - 11, y - cy, x - w / 2 - 4, y + cy), r=(x + w / 2 + 4, y - cy, x + w / 2 + 11, y + cy)).items(): p = patch(*r); s[k] = score(p, t["type"]) if p is not None else -99
    v, g = min(s["u"], s["d"]), min(s["l"], s["r"]); ax = "v" if v > g else "h"; out[t["id"]] = ax; cnt[(t["orient"], ax)] += 1
    if ax != t["orient"]: dis.append((t["type"], t["x"], t["y"], t["win"], t["orient"], ax, {k: round(q) for k, q in s.items()}, t["tile"]))
print("elongated", len(out), "netlist axis -> measured", dict(cnt)); print("different, not RAM:"); [print("  ", d) for d in dis if d[-1] != "RAM"][:0]
z = [d for d in dis if d[-1] != "RAM"]; print(len(z)); [print("  ", d) for d in z[:60]]; r = [d for d in dis if d[-1] == "RAM"]; print("RAM", len(r)); [print("  ", d) for d in r[:12]]; json.dump(out, open("../out/axis.json", "w"))
