"""redslv.py <work> [maxarea] [gallery.png] : redundant-window slivers. A diffusion piece (stitch groups
merged) with no transistor terminals, linked only by contacts / pads, to >= 2 metal groups, where every
contact place on it also reaches another (larger) diffusion piece: the contact's own link survives
without it, so its only effect is to join the metals of different contacts. Lists the ones whose removal
(all candidates removed at once) splits nets, with the nets' terminal counts."""
import sys, os, json
from collections import defaultdict, Counter
import numpy as np
sys.path.insert(0, r"D:/kb1013vk1-2/tools")
import egraph
work = sys.argv[1]; maxa = int(sys.argv[2]) if len(sys.argv) > 2 else 600
gal = sys.argv[3] if len(sys.argv) > 3 else None
D = egraph.load(work); KINDS = egraph.KINDS; key = D["key"]; E = D["E"]; rem = D["removed"].copy()
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
ar = egraph.piece_areas(work, tiles); w = egraph.terminal_weights(D)
ST = KINDS.index("stitch"); ck = (KINDS.index("contact"), KINDS.index("pad"))
par = {}
def find(x):
    r = x
    while par.get(r, r) != r: r = par[r]
    while par.get(x, x) != r: par[x], x = r, par[x]
    return r
inc = defaultdict(list)
for i in range(len(E)):
    if rem[i]: continue
    u, v = int(E[i, 0]), int(E[i, 1])
    if int(E[i, 2]) == ST:
        a, b = find(u), find(v)
        if a != b: par[a] = b
    else: inc[u].append(i); inc[v].append(i)
groups = defaultdict(list)
for n in range(len(key)):
    kk = key[n]
    if isinstance(kk, tuple) and len(kk) == 3 and kk[1] in ("D", "M"): groups[find(n)].append(n)
# contact place -> set of D groups reached there (per metal group)
place_d = defaultdict(set)
for i in range(len(E)):
    if rem[i] or int(E[i, 2]) not in ck: continue
    u, v = int(E[i, 0]), int(E[i, 1])
    for a, b in ((u, v), (v, u)):
        if isinstance(key[a], tuple) and len(key[a]) == 3 and key[a][1] == "D" and key[b][1] == "M":
            place_d[(round(float(E[i, 3])), round(float(E[i, 4])), find(b))].add(find(a))
subs = {}; T = {t["id"]: t for t in tiles}
def bbox(members):
    xs0, ys0, xs1, ys1 = [], [], [], []
    for n in members:
        k = key[n]
        if k[0] not in subs: subs[k[0]] = np.load(os.path.join(work, "tiles", k[0], "sub.npz"))["sreg"]
        ys, xs = np.nonzero(subs[k[0]] == int(k[2]))
        if len(xs): xs0.append(xs.min() + T[k[0]]["ox"]); xs1.append(xs.max() + T[k[0]]["ox"]); ys0.append(ys.min() + T[k[0]]["oy"]); ys1.append(ys.max() + T[k[0]]["oy"])
    return (min(xs0), min(ys0), max(xs1), max(ys1)) if xs0 else None
gsize = {}
for g_, m in groups.items():
    gsize[g_] = max(ar.get(key[n], 0) for n in m)
cands = []
for g_, members in groups.items():
    if key[members[0]][1] != "D": continue
    if any(w[n] != [0, 0, 0] for n in members): continue
    area = gsize[g_]
    if area > maxa: continue
    links = [i for n in members for i in inc[n]]
    if not links or any(int(E[i, 2]) not in ck for i in links): continue
    metals = set(); places = []; ok = True
    for i in links:
        u, v = int(E[i, 0]), int(E[i, 1]); o = v if find(u) == g_ else u
        mg = find(o); metals.add(mg)
        pl = (round(float(E[i, 3])), round(float(E[i, 4])), mg)
        others = [d for d in place_d[pl] if d != g_ and gsize.get(d, 0) > area]
        if not others: ok = False; break
        places.append(pl)
    if not ok or len(metals) < 2: continue
    bb = bbox(members)
    if bb is None or min(bb[2] - bb[0], bb[3] - bb[1]) + 1 > 8: continue
    cands.append((g_, members, links, area, bb, metals))
print("redundant-window slivers:", len(cands))
# which of them split nets: remove all their links, components, and check the metals' components
for _, _, links, _, _, _ in cands:
    for i in links: rem[i] = True
D2 = dict(D); D2["removed"] = rem
comp2 = egraph.components(D2)
comp = np.load(os.path.join(work, "egraph_comp.npy"))
gid = {int(k): v for k, v in json.load(open(os.path.join(work, "egraph_gid.json"))).items()}
tc = defaultdict(Counter)
for t in D["TR"]:
    if t[4] >= 0: tc[int(comp2[t[4]])]["g" + t[2]] += 1
    for k in (5, 6):
        if t[k] >= 0: tc[int(comp2[t[k]])]["sd" + t[2]] += 1
rows = []
for g_, members, links, area, bb, metals in cands:
    cs = sorted({int(comp2[m]) for m in metals})
    split = len(cs) > 1
    net = gid.get(int(comp[members[0]]))
    # contact places relative to the sliver: "across" = beside its long side (a gap between frames),
    # "end" = at / beyond an end of its long axis (a real crossunder strip between two contacts)
    horiz = (bb[2] - bb[0]) >= (bb[3] - bb[1])
    pos = sorted({(round(float(E[i, 3])), round(float(E[i, 4]))) for i in links})
    cls = []
    for cx, cy in pos:
        if horiz: inside = bb[0] + 3 <= cx <= bb[2] - 3
        else: inside = bb[1] + 3 <= cy <= bb[3] - 3
        cls.append("across" if inside else "end")
    kind = "GAP" if all(c == "across" for c in cls) else ("XU" if all(c == "end" for c in cls) else "mix")
    rows.append((split, net, bb, area, len(links), [dict(tc[c]) for c in cs], kind, pos))
rows.sort(key=lambda r: (not r[0], r[1] if r[1] is not None else -1))
for split, net, bb, area, nl, tcs, kind, pos in rows:
    print(f"{'SPLIT' if split else 'same '} {kind:4s} net {net} bbox {tuple(int(v) for v in bb)} area {area} links {nl} at {pos} parts {tcs if split else ''}")
if gal:
    import cv2
    nm = np.load(os.path.join(work, "full", "nm.npy"), mmap_mode="r")
    ims = []
    for split, net, bb, area, nl, tcs, kind, pos in rows:
        if not split: continue
        cx, cy = (bb[0] + bb[2]) // 2, (bb[1] + bb[3]) // 2
        c = np.ascontiguousarray(nm[cy - 30:cy + 30, cx - 50:cx + 50]).copy()
        c[bb[1] - cy + 30:bb[3] - cy + 31, bb[0] - cx + 50:bb[2] - cx + 51][:, :, 2] = 255
        c = cv2.resize(c, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
        cv2.putText(c, f"{cx},{cy} n{net}", (3, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1)
        ims.append(c)
    while len(ims) % 3: ims.append(np.zeros_like(ims[0]))
    cv2.imwrite(gal, np.vstack([np.hstack(ims[r:r + 3]) for r in range(0, len(ims), 3)]))
