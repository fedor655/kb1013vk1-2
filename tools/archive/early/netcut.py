"""netcut.py <work> NET [map.png] : where a net that looks like two merged nets joins. Seeds A = metal pieces carrying
p gates and no direct contact to a source / drain diffusion (a clock / precharge line); seeds B = diffusion
pieces carrying n sources / drains (ground). Prints the minimum edge cut between A and B inside the net
(edge kind, position, both pieces) and, for pieces that are seeds of both kinds through one tile piece,
the piece itself (an intra-tile merge: needs a metal cut, not an edge cut)."""
import sys, os, json
from collections import defaultdict, Counter
import numpy as np
import networkx as nx
sys.path.insert(0, r"D:/kb1013vk1-2/tools")
import egraph
work, net = sys.argv[1], int(sys.argv[2])
D = egraph.load(work); comp = np.load(os.path.join(work, "egraph_comp.npy"))
gid = {int(k): v for k, v in json.load(open(os.path.join(work, "egraph_gid.json"))).items()}
innet = np.array([gid.get(int(c)) == net for c in comp])
key = D["key"]; KINDS = egraph.KINDS
gates = defaultdict(Counter); sd = defaultdict(Counter)
for t in D["TR"]:
    if t[4] >= 0 and innet[t[4]]: gates[t[4]][t[2]] += 1
    for k in (5, 6):
        if t[k] >= 0 and innet[t[k]]: sd[t[k]][t[2]] += 1
E = D["E"][~D["removed"]]
G = nx.Graph()
contact_sd = defaultdict(Counter)
for u, v, kd, x, y in E:
    u, v = int(u), int(v)
    if not (innet[u] and innet[v]) or u == v: continue
    if G.has_edge(u, v): G[u][v]["capacity"] += 1; continue
    G.add_edge(u, v, capacity=1, kind=KINDS[int(kd)], x=x, y=y)
    if KINDS[int(kd)] == "contact":
        if sd.get(v): contact_sd[u].update(sd[v])
        if sd.get(u): contact_sd[v].update(sd[u])
A = [n for n, g in gates.items() if g["p"] > 0 and not contact_sd[n]["n"]]
B = [n for n, c in sd.items() if c["n"] > 0]
both = [n for n, g in gates.items() if g["p"] > 0 and contact_sd[n]["n"]]
print(f"net {net}: nodes {int(innet.sum())}, A seeds {len(A)} (p-gate pieces), B seeds {len(B)} (n S/D pieces), mixed pieces {len(both)}")
for n in both: print("  mixed piece", key[n], dict(gates[n]), "contacted S/D", dict(contact_sd[n]))
S, T = "SRC", "SNK"
for n in A: G.add_edge(S, n, capacity=10 ** 6)
for n in B: G.add_edge(n, T, capacity=10 ** 6)
cut_value, (side_s, side_t) = nx.minimum_cut(G, S, T)
print("min cut", cut_value)
for u in side_s:
    if u == S: continue
    for v in G[u]:
        if v in side_t and v != T:
            e = G[u][v]
            print(f"  cut {e['kind']:8s} at ({e['x']:.0f},{e['y']:.0f}) x{e['capacity']}  {key[u]} -> {key[v]}")

if len(sys.argv) > 3 and not sys.argv[3].startswith("crop="):
    import cv2
    tiles = {t["id"]: t for t in json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]}
    STEP = 4; Hd, Wd = 7600 // STEP, 9700 // STEP
    gm = np.load(os.path.join(work, "gm.npy"), mmap_mode="r")
    img = (np.ascontiguousarray(gm[0:7600:STEP, 0:9700:STEP]) * 0.45).astype(np.uint8)
    sideA = {n for n in side_s if n != S}
    by_tile = defaultdict(list)
    for i in np.nonzero(innet)[0]:
        k = key[i]
        if isinstance(k, tuple) and len(k) == 3 and k[0] in tiles: by_tile[k[0]].append((k[1], int(k[2]), i in sideA))
    for tid, ks in by_tile.items():
        t = tiles[tid]; z = np.load(os.path.join(work, "tiles", tid, "sub.npz")); c = t["core"]
        for L, lab, a in ks:
            arr = z["smreg" if L == "M" else "sreg"]
            ys, xs = np.nonzero(arr == lab)
            gx, gy = xs + t["ox"], ys + t["oy"]
            ok = (gx >= c[0]) & (gx < c[2]) & (gy >= c[1]) & (gy < c[3])
            col = (255, 255, 0) if a else (0, 0, 255)
            if L == "D": col = tuple(int(v * 0.6) for v in col)
            img[np.clip(gy[ok] // STEP, 0, Hd - 1), np.clip(gx[ok] // STEP, 0, Wd - 1)] = col
    for u in side_s:
        if u == S: continue
        for v in G[u]:
            if v in side_t and v != T:
                e = G[u][v]; cv2.circle(img, (int(e["x"] // STEP), int(e["y"] // STEP)), 12, (0, 255, 0), 2)
    cv2.imwrite(sys.argv[3], img)
    print("map", sys.argv[3])

# crops: extra args "crop=x0,y0,x1,y1,zoom,out.png" render the no-metal | metal photo with the net's pieces by
# side (A = cyan, B = red; diffusion pieces on the no-metal half, metal pieces on the metal half) and the
# net's edges inside the crop (green = cut edge, white = A-A, magenta = B-B)
crops = [a[5:].split(",") for a in sys.argv[3:] if a.startswith("crop=")]
if crops:
    import cv2
    tiles = {t["id"]: t for t in json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]}
    nm = np.load(os.path.join(work, "full", "nm.npy"), mmap_mode="r"); gm = np.load(os.path.join(work, "gm.npy"), mmap_mode="r")
    sideA = {n for n in side_s if n != S}
    subs = {}
    for cr in crops:
        x0, y0, x1, y1 = map(int, cr[:4]); Z = float(cr[4]); outp = cr[5]
        a = np.ascontiguousarray(nm[y0:y1, x0:x1]).copy(); b = np.ascontiguousarray(gm[y0:y1, x0:x1]).copy()
        oa, ob = a.copy(), b.copy()
        for i in np.nonzero(innet)[0]:
            k = key[i]
            if not (isinstance(k, tuple) and len(k) == 3 and k[0] in tiles): continue
            t = tiles[k[0]]; c = t["core"]
            if c[2] <= x0 or c[0] >= x1 or c[3] <= y0 or c[1] >= y1: continue
            if k[0] not in subs: subs[k[0]] = np.load(os.path.join(work, "tiles", k[0], "sub.npz"))
            arr = subs[k[0]]["smreg" if k[1] == "M" else "sreg"]
            X0, Y0 = max(x0, c[0]) - t["ox"], max(y0, c[1]) - t["oy"]; X1, Y1 = min(x1, c[2]) - t["ox"], min(y1, c[3]) - t["oy"]
            m = arr[Y0:Y1, X0:X1] == int(k[2])
            if not m.any(): continue
            col = (255, 255, 0) if i in sideA else (0, 0, 255)
            tgt = ob if k[1] == "M" else oa
            sl = tgt[Y0 + t["oy"] - y0:Y1 + t["oy"] - y0, X0 + t["ox"] - x0:X1 + t["ox"] - x0]
            sl[m] = col
        a = cv2.addWeighted(a, 0.5, oa, 0.5, 0); b = cv2.addWeighted(b, 0.5, ob, 0.5, 0)
        a = cv2.resize(a, None, fx=Z, fy=Z, interpolation=cv2.INTER_CUBIC); b = cv2.resize(b, None, fx=Z, fy=Z, interpolation=cv2.INTER_CUBIC)
        W = a.shape[1]; im = np.hstack([a, b])
        for u, v, kd, x, y in E:
            u, v = int(u), int(v)
            if not (innet[u] and innet[v]) or not (x0 <= x < x1 and y0 <= y < y1): continue
            au, av = u in sideA, v in sideA
            col = (0, 255, 0) if au != av else ((255, 255, 255) if au else (255, 0, 255))
            for off in (0, W):
                P_ = (int((x - x0) * Z) + off, int((y - y0) * Z))
                cv2.circle(im, P_, 5, col, 1)
                cv2.putText(im, KINDS[int(kd)][:2], (P_[0] + 5, P_[1] - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.3, col, 1)
        for gx in range((x0 // 50 + 1) * 50, x1, 50):
            for off in (0, W):
                X = int((gx - x0) * Z) + off; cv2.line(im, (X, 0), (X, 8), (0, 0, 255), 1)
                cv2.putText(im, str(gx), (X + 2, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 0, 255), 1)
        for gy in range((y0 // 50 + 1) * 50, y1, 50):
            Y = int((gy - y0) * Z); cv2.line(im, (0, Y), (8, Y), (0, 0, 255), 1)
            cv2.putText(im, str(gy), (2, Y - 2), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 0, 255), 1)
        cv2.imwrite(outp, im); print("crop", outp, im.shape)
