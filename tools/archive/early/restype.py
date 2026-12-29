"""restype.py <work> : the rescued transistors of egraph (":rescued", ":rescued_c"): their type (from the p-well map)
against the colour of their source / drain diffusion pieces (pure n+ / p+ pixels of the pixel classes, as extract.py
types by colour), and how many tiles have an empty well map."""
import sys, os, json, pickle, collections
import numpy as np
work = sys.argv[1]
D = pickle.load(open(os.path.join(work, "egraph.pkl"), "rb"))
key, TR = D["key"], D["TR"]
tiles = {t["id"]: t for t in json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]}
emp = []
for tid in sorted(tiles):
    w = np.load(os.path.join(work, "tiles", tid, "labels.npz"))["well"]
    if not w.any(): emp.append(tid)
print(f"tiles with an empty well map: {len(emp)} of {len(tiles)}: {' '.join(emp)}")
cache = {}
def cnt(tid):
    if tid not in cache:
        if len(cache) > 4: cache.clear()
        s = np.load(os.path.join(work, "tiles", tid, "sub.npz"))["sreg"]; pc = np.load(os.path.join(work, "tiles", tid, "labels.npz"))["pc"]
        nn = np.bincount(s.ravel(), weights=(pc == 2).ravel(), minlength=s.max() + 1)
        pp = np.bincount(s.ravel(), weights=(pc == 4).ravel(), minlength=s.max() + 1)
        cache[tid] = (nn, pp)
    return cache[tid]
st = collections.Counter(); bad = []
for t in TR:
    src = str(t[7])
    if not src.endswith((":rescued", ":rescued_c")): continue
    nv = pv = 0.0
    for k in (5, 6):
        kk = key[t[k]] if t[k] >= 0 else None
        if isinstance(kk, tuple) and len(kk) == 3 and kk[1] == "D":
            nn, pp = cnt(kk[0]); nv += nn[kk[2]]; pv += pp[kk[2]]
    col = "?" if nv + pv < 4 else ("n" if nv > pv else "p")
    st[(src.split(":")[1], t[2], col)] += 1
    if col != "?" and col != t[2]: bad.append((t[0], t[1], t[2], col, int(nv), int(pv), src))
for k, v in sorted(st.items()): print(k, v)
print(len(bad), "disagree; by tile:", collections.Counter(b[6].split(":")[0] for b in bad).most_common())
for b in sorted(bad, key=lambda b: (b[1], b[0]))[:40]: print("  ", b)
