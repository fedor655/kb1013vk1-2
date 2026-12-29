"""wl.py netlist.json workdir [out.json] [netlist the maps belong to] : channel sizes and node capacitances from the photos.
Every transistor gets "wl": [W, L] in photo pixels (gate window seen on the no-metal photo, direction of the current from the
netlist's "orient" and the exceptions below); every net gets "cap" = gate area + diffusion area / 4 + metal area / 15 (px^2),
taken from the net maps gnetM.npy / gnetD.npy of the same build plus the MOS capacitors in "caps"."""
import json, sys, os, collections
import numpy as np
SERIES = {(8893, 6795), (8881, 6935)}                       # L-shaped long channels, current along the L (slow inverter of clock B)
TURN = {(9214, 6769): "h", (9190, 6780): "h", (9256, 5453): "h"}      # direction measured on the photo, "orient" is wrong there
def wl(t):
    w, h, a = t.get("win") or (5, 7, 35); x, y = round(t["x"]), round(t["y"])
    if t.get("tile") == "ROM": return [3, 8] if t["type"] == "p" else [7, 5]        # a cell of rom_pmos.py: window 8 x 3 px, current along the 8
    if max(w, h) > 400: return [7, 5]
    if any(abs(x - q[0]) <= 1 and abs(y - q[1]) <= 1 for q in SERIES): return [6, round(a / 6)]
    if a < .55 * w * h and max(w, h) >= 12: return [round(a / 7), 7] if t["tile"] != "RAM" else ([h, w] if h <= 4 else [w, h])
    if t.get("tile") == "ROMT": return [max(w, h), max(5, min(w, h))]
    if t.get("tile") == "RAM" and w >= 16: return [h, w] if h <= 4 else [w, h]      # thin windows of the access keys: current along the window
    if t.get("tile") == "RAM" and h <= 4 and w >= 10: return [3, 21 if t["type"] == "p" else 25]        # an access key whose window is seen only in part (3.2 bit 2, 1.6 bit 2, 2.6 bit 3): all cells are alike
    if t.get("tile") == "RAM" and (not t.get("win") or a < 8): return [3, 7]        # a cell transistor whose window is not seen (3.5 bit 2) or is a dot (4.C bit 3)
    o = t["orient"]
    for q, d in TURN.items():
        if abs(x - q[0]) <= 1 and abs(y - q[1]) <= 1: o = d
    return [w, h] if o == "v" else [h, w]
def main(src, work, dst, maps=None):
    """maps: the netlist whose numbering the maps have (the build with the normal ROM bits), if src is numbered differently"""
    nl = json.load(open(src)); T = nl["transistors"]; A = collections.Counter(); own = {}
    if maps:                                                 # its net -> net of src, by the transistors standing at the same place
        k = lambda t: (t["x"], t["y"], t["type"]); M = {k(t): t for t in json.load(open(maps))["transistors"]}; V = collections.defaultdict(collections.Counter)
        for t in T:
            if k(t) in M:
                for q in "gsd": V[M[k(t)][q]][t[q]] += 1
        own = {a: v.most_common(1)[0][0] for a, v in V.items()}
    for t in T: t["wl"] = wl(t); A[t["g"]] += (t["wl"][0] + 2) * (t["wl"][1] + 2)
    for f, k in (("gnetM.npy", 1 / 15), ("gnetD.npy", 1 / 4)):
        g = np.load(os.path.join(work, f), mmap_mode="r"); c = np.zeros(1, np.int64)
        for y in range(0, g.shape[0], 512):
            q = np.asarray(g[y:y + 512]).ravel(); b = np.bincount(q[q >= 0]); 
            if len(b) > len(c): c = np.pad(c, (0, len(b) - len(c)))
            c[:len(b)] += b
        for n in np.nonzero(c)[0].tolist(): A[own.get(n, n if not maps else -1)] += float(c[n]) * k
    for c in nl.get("caps", []):
        w, h, a = c.get("win") or (5, 5, 25)
        for n in (c["g"], c["to"]): A[n] += a * 1.3
    for n in nl.get("rom_nets", {}): A[int(n)] += 2000                       # a bit line: p+ strip 1450 x 5 px (rom_pmos.py)
    for n, v in nl["nets"].items():
        if int(n) in A: v["cap"] = round(float(A[int(n)]), 1)
    json.dump(nl, open(dst, "w")); r = np.array([t["wl"][0] / t["wl"][1] for t in T if t["tile"] != "ROM"]); print("W/L of", len(r), "transistors:", {f"<{b}": int((r < b).sum()) for b in (.1, .25, .5, 1, 2, 5, 20, 1e9)})
if __name__ == "__main__": main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else sys.argv[1], sys.argv[4] if len(sys.argv) > 4 else None)
