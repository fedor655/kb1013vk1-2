"""earchk.py [nl.json] : ears of every gate window: small closed bright squares beyond the strip on the two free sides (a gate has them, a MOS capacitor inside a strip has none) -> out/earchk.json"""
import json, sys, numpy as np, collections
nl = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "chip_netlist.json")); T = nl["transistors"]; LV = (88, 104, 120)
M = {k: np.load(f"lev_{k}.npy", mmap_mode="r") for k in LV}; ST = {k: np.load(f"lev_{k}.npz")["st"] for k in LV}; H, W = M[88].shape
def ear(k, x, y, dx, dy, own, half):
    """area of the small closed square met first beyond the window's frame in the direction (dx, dy) (>= 2 of 5 rays), else 0; second value: distance to the first big area"""
    S, st = M[k], ST[k]; hit = collections.Counter(); far = []
    for off in (-2, -1, 0, 1, 2):
        for s in range(1, 30):
            xx, yy = x + dx * s + (off if dy else 0), y + dy * s + (off if dx else 0)
            if not (0 <= xx < W and 0 <= yy < H): break
            v = int(S[yy, xx])
            if v == 0 or v == own: continue
            if st[v, 4] < 110 and max(st[v, 2], st[v, 3]) <= 24: hit[v] += 1
            else: far.append(s)
            break
    if hit and hit.most_common(1)[0][1] >= 2: return int(st[hit.most_common(1)[0][0], 4]), None
    return 0, (min(far) if far else None)
if __name__ == "__main__":
    out = []; cnt = collections.Counter()
    for t in T:
        if t["tile"] in ("ROM", "RAM", "IR", "CINV", "TREE", "IRT") or (2440 < t["x"] < 7000 and 4690 < t["y"] < 6480): continue
        x, y = int(round(t["x"])), int(round(t["y"])); fr = (1, 0) if t["orient"] == "v" else (0, 1); e = [0, 0]; w0 = None
        for k in LV:
            v0 = np.asarray(M[k][y - 1:y + 2, x - 1:x + 2]).ravel(); v0 = v0[v0 > 0]
            if not len(v0): continue
            o = int(np.bincount(v0).argmax()); a, b, w, h, ar = (int(q) for q in ST[k][o])
            if ar > 6000 or min(w, h) > 40: continue
            w0 = w0 or [w, h, ar]; cx, cy = (a + w // 2, b + h // 2) if max(w, h) < 30 else (x, y)
            for i, sg in enumerate((-1, 1)):
                if not e[i]: e[i] = ear(k, cx, cy, fr[0] * sg, fr[1] * sg, o, 0)[0]
        n = sum(q > 0 for q in e); cnt[n] += 1; out.append(dict(id=t["id"], x=t["x"], y=t["y"], type=t["type"], g=t["g"], s=t["s"], d=t["d"], o=t["orient"], tile=t["tile"], win=w0, ear=e, n=n))
    print(dict(cnt)); json.dump(out, open("../out/earchk.json", "w")); z = [o for o in out if o["n"] == 0]
    print("no ears:", len(z), "types", collections.Counter(o["type"] for o in z)); print("columns", collections.Counter((o["o"], int(o["x"]) // 20 * 20) for o in z if o["o"] == "v").most_common(12), "rows", collections.Counter((o["o"], int(o["y"]) // 20 * 20) for o in z if o["o"] == "v").most_common(12), "h columns", collections.Counter(int(o["x"]) // 20 * 20 for o in z if o["o"] == "h").most_common(12))
