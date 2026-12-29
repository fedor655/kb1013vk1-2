"""Channels of wide transistors that the window detector missed (input to egraph.py build).

The window detector finds gates as small thin-oxide openings framed by a dark oxide step.
A wide transistor (output drivers, bus drivers, array cells) has a long thin-oxide stripe
across its diffusion instead, with no dark frame: in the no-metal photo it is an orange
band (LAB a* 10-25 above the green / olive diffusion around it). The extractor then sees
one diffusion region where source and drain are, and the two nets merge (often a rail
with an output, or VDD with VSS through a driver pair).

A stripe is accepted as a channel when
  * its pixels lie inside one diffusion sub-piece and are redder than that piece's median
    by >= DA, it is 3..TMAX px thick and >= LMIN px long (after a 3x3 opening);
  * extended along its own axis up to the piece's edges it cuts the piece: the pixels just
    beyond its two long sides belong to different parts once all stripes are removed;
  * metal covers >= MCOV of it (the aluminium gate).
Then the stripe pixels are taken out of the diffusion sub-piece array (the parts become
separate sub-pieces of the same original region) and a transistor G = the metal over the
stripe, S/D = the two parts is added.

    from chan import tile_channels
    new_tr, sreg, oreg = tile_channels(work, tile, sreg, oreg, smreg)
CLI (debug): python -I chan.py <work> <tile_id> [out.png]
"""
import os, sys, json
import numpy as np
import cv2
from scipy import ndimage as ndi

DA = 12           # a* above the piece interior (30th percentile)
TMAX = 13         # thickest channel stripe core, px
LMIN = 10         # shortest stripe, px
ASPECT = 1.8      # length / thickness
MCOV = 0.4        # metal coverage of the stripe
SIDE = 3          # px beyond the stripe edge where the S / D parts are looked up
MIN_PART = 30     # px: smallest S / D part
FILL = 0.6        # stripe pixels / (length x thickness): straight bands only
EDGE = 3.5        # px: edge fringe left out of the stripe search
EXT = 10          # px: longest extension of a stripe towards the piece's edge


def _axes(ys, xs):
    """centre, unit long axis, unit normal, length and thickness of a pixel set"""
    cy, cx = ys.mean(), xs.mean()
    c = np.cov(np.vstack([xs - cx, ys - cy])) if len(xs) > 2 else np.eye(2)
    ev, evec = np.linalg.eigh(c)
    u = evec[:, 1]; n = evec[:, 0]                          # (x, y) components
    pu = (xs - cx) * u[0] + (ys - cy) * u[1]; pn = (xs - cx) * n[0] + (ys - cy) * n[1]
    return cx, cy, u, n, pu.max() - pu.min() + 1, pn.max() - pn.min() + 1


def tile_channels(work, t, sreg, oreg, smreg, debug=None, exclude=None):
    """exclude: boxes [x0, y0, x1, y1, ...] in chip coordinates; a stripe whose centre lies in one is
    a crossunder (diffusion under a metal line, not a gate): it is neither cut nor made a transistor"""
    d = os.path.join(work, "tiles", t["id"])
    nm = cv2.imread(os.path.join(d, "nm.png"))
    A = cv2.cvtColor(nm, cv2.COLOR_BGR2LAB)[:, :, 1].astype(np.float32)
    z = np.load(os.path.join(d, "labels.npz"))
    pc, dnet = z["pc"], z["dnet"]
    tn = json.load(open(os.path.join(d, "netlist.json")))
    H, W = sreg.shape
    valid = np.zeros(len(oreg), bool)
    o = oreg.copy(); o[o >= len(dnet)] = 0
    valid[1:] = dnet[o[1:]] >= 0
    D = (sreg > 0) & valid[sreg]
    # keep away from contact openings (their pale frames are not channels)
    excl = np.zeros((H, W), bool)
    for w in tn["windows"]:
        if w["type"] == "contact":
            excl[max(0, w["y0"] - 3):w["y1"] + 3, max(0, w["x0"] - 3):w["x1"] + 3] = True
    # the dark oxide steps at a piece's edge leave a reddish fringe 3-5 px wide all around it;
    # look for stripes only in the interior and extend them to the edges afterwards
    dist = ndi.distance_transform_edt(D)
    inner = D & (dist > EDGE) & ~excl
    nlab = int(sreg.max()) + 1
    ref = np.zeros(nlab, np.float32)
    li = np.where(inner, sreg, 0)
    order = np.argsort(li.ravel(), kind="stable"); sv = li.ravel()[order]; av = A.ravel()[order]
    starts = np.searchsorted(sv, np.arange(nlab)); ends = np.searchsorted(sv, np.arange(nlab), side="right")
    for k in range(1, nlab):
        if ends[k] > starts[k]: ref[k] = np.percentile(av[starts[k]:ends[k]], 30)
        else: ref[k] = 1e9
    cand = inner & (A - ref[sreg] >= DA)
    cand = cv2.morphologyEx(cand.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool)
    cl, ncl = ndi.label(cand)
    stripes = []
    for k, sl in enumerate(ndi.find_objects(cl), start=1):
        if sl is None: continue
        m = cl[sl] == k
        ys, xs = np.nonzero(m); ys = ys + sl[0].start; xs = xs + sl[1].start
        if len(ys) < LMIN * 2: continue
        s_ids = sreg[ys, xs]; s = int(np.bincount(s_ids).argmax())
        keep_ = s_ids == s; ys, xs = ys[keep_], xs[keep_]
        if len(ys) < LMIN * 2: continue
        cx, cy, u, n, ln, th = _axes(ys, xs)
        if th > TMAX or ln < LMIN or ln < ASPECT * th or len(ys) < FILL * ln * th: continue
        stripes.append(dict(s=s, ys=ys, xs=xs, cx=cx, cy=cy, u=u, n=n, ln=ln, th=th))
    if exclude:
        ox, oy = t.get("ox", 0), t.get("oy", 0)
        stripes = [st for st in stripes
                   if not any(b[0] <= st["cx"] + ox <= b[2] and b[1] <= st["cy"] + oy <= b[3] for b in exclude)]
    # extend every stripe along its axis to the piece's edges: march from each pixel
    for st in stripes:
        ext_y, ext_x = [st["ys"]], [st["xs"]]
        for sgn in (1, -1):
            yy, xx = st["ys"].astype(np.float32), st["xs"].astype(np.float32)
            alive = np.ones(len(yy), bool)
            for step in range(1, EXT + 1):
                py = np.round(yy + sgn * step * st["u"][1]).astype(int); px = np.round(xx + sgn * step * st["u"][0]).astype(int)
                ok = alive & (py >= 0) & (py < H) & (px >= 0) & (px < W)
                ok[ok] &= sreg[py[ok], px[ok]] == st["s"]
                alive = ok
                if not alive.any(): break
                ext_y.append(py[alive]); ext_x.append(px[alive])
        st["cy_"], st["cx_"] = np.concatenate(ext_y), np.concatenate(ext_x)
    # validate per piece: remove all its stripes, label the rest, look at both sides
    by_piece = {}
    for st in stripes: by_piece.setdefault(st["s"], []).append(st)
    new_tr, cuts = [], []
    next_id = int(sreg.max()) + 1
    oreg_l = list(oreg)
    for s, sts in by_piece.items():
        live = list(sts)
        while live:
            ys_all = np.concatenate([st["cy_"] for st in live]); xs_all = np.concatenate([st["cx_"] for st in live])
            y0, y1 = max(0, ys_all.min() - 40), min(H, ys_all.max() + 41)
            x0, x1 = max(0, xs_all.min() - 40), min(W, xs_all.max() + 41)
            sub = sreg[y0:y1, x0:x1]
            piece = sub == s
            # the piece may extend beyond the box: use the whole piece if so
            if piece.sum() < (sreg == s).sum():
                yy, xx = np.nonzero(sreg == s)
                y0, y1, x0, x1 = yy.min(), yy.max() + 1, xx.min(), xx.max() + 1
                sub = sreg[y0:y1, x0:x1]; piece = sub == s
            cutm = np.zeros(piece.shape, bool); cutm[ys_all - y0, xs_all - x0] = True
            parts, npart = ndi.label(piece & ~cutm)
            areas = np.bincount(parts.ravel(), minlength=npart + 1)
            bad = []
            for st in live:
                sides = []
                for sgn in (1, -1):
                    off = st["th"] / 2 + SIDE
                    py = np.round(st["ys"] + sgn * off * st["n"][1]).astype(int) - y0
                    px = np.round(st["xs"] + sgn * off * st["n"][0]).astype(int) - x0
                    ok = (py >= 0) & (py < parts.shape[0]) & (px >= 0) & (px < parts.shape[1])
                    v = parts[py[ok], px[ok]]; v = v[v > 0]
                    sides.append(int(np.bincount(v).argmax()) if len(v) else 0)
                st["sides"] = sides
                if sides[0] == 0 or sides[1] == 0 or sides[0] == sides[1] or \
                        areas[sides[0]] < MIN_PART or areas[sides[1]] < MIN_PART:
                    bad.append(st)
            if not bad: break
            badi = {id(b) for b in bad}
            live = [st for st in live if id(st) not in badi]
        if not live: continue
        # metal over each stripe
        keep = []
        for st in live:
            mv = smreg[st["ys"], st["xs"]]; mv = mv[mv > 0]
            if len(mv) < MCOV * len(st["ys"]): st["why"] = "no metal"; continue
            st["g"] = int(np.bincount(mv).argmax()); keep.append(st)
        if not keep: continue
        # commit: cut the piece; parts that the kept stripes separate become new sub-pieces
        ys_all = np.concatenate([st["cy_"] for st in keep]); xs_all = np.concatenate([st["cx_"] for st in keep])
        yy, xx = np.nonzero(sreg == s)
        y0, y1, x0, x1 = yy.min(), yy.max() + 1, xx.min(), xx.max() + 1
        sub = sreg[y0:y1, x0:x1]; piece = sub == s
        cutm = np.zeros(piece.shape, bool); cutm[ys_all - y0, xs_all - x0] = True
        parts, npart = ndi.label(piece & ~cutm)
        newid = {0: 0}
        big = int(np.bincount(parts[parts > 0]).argmax()) if npart else 0
        for p in range(1, npart + 1):
            if p == big: newid[p] = s
            else:
                newid[p] = next_id; oreg_l.append(oreg[s]); next_id += 1
        lut = np.array([newid[p] for p in range(npart + 1)], np.int32)
        sub[piece] = lut[parts[piece]]                       # stripe pixels -> 0
        for st in keep:
            sides = []
            for sgn in (1, -1):
                off = st["th"] / 2 + SIDE
                py = np.round(st["ys"] + sgn * off * st["n"][1]).astype(int)
                px = np.round(st["xs"] + sgn * off * st["n"][0]).astype(int)
                ok = (py >= 0) & (py < H) & (px >= 0) & (px < W)
                v = sreg[py[ok], px[ok]]; v = v[v > 0]
                sides.append(int(np.bincount(v).argmax()) if len(v) else 0)
            if 0 in sides or sides[0] == sides[1]: continue
            # type: olive / green (b high) n+, cyan p+, voted over both parts
            ty = _type_of(pc, sreg, sides)
            orient = "h" if abs(st["n"][0]) > abs(st["n"][1]) else "v"
            new_tr.append(dict(x=float(st["cx"]), y=float(st["cy"]), type=ty, orient=orient,
                               g=st["g"], s=sides[0], d=sides[1], ln=float(st["ln"]), th=float(st["th"])))
            cuts.append(st)
    oreg_new = np.array(oreg_l, np.int32)
    if debug:
        im = nm.copy()
        for st in stripes:
            col = (0, 0, 255)
            if any(st is c for c in cuts): col = (0, 255, 0)
            elif st.get("why") == "no metal": col = (255, 0, 255)
            im[st["ys"], st["xs"]] = col
        cv2.imwrite(debug, im)
    return new_tr, sreg, oreg_new, len(stripes)


def _type_of(pc, sreg, parts):
    nv = pv = 0
    for p in parts:
        v = pc[sreg == p]
        nv += int((v == 2).sum()); pv += int((v == 4).sum())
    if nv + pv < 4: return "n" if nv >= pv else "p"
    return "n" if nv > pv else "p"


def main():
    work, tid = sys.argv[1], sys.argv[2]
    tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
    t = next(t for t in tiles if t["id"] == tid)
    z = np.load(os.path.join(work, "tiles", tid, "sub.npz"))
    tr, sreg, oreg, nst = tile_channels(work, t, z["sreg"].copy(), z["oreg"], z["smreg"],
                                        debug=sys.argv[3] if len(sys.argv) > 3 else None)
    print(f"{tid}: {nst} stripes, {len(tr)} new transistors (n {sum(r['type'] == 'n' for r in tr)}, p {sum(r['type'] == 'p' for r in tr)})")
    for r in tr[:30]:
        print(f"  ({r['x'] + t['ox']:.0f},{r['y'] + t['oy']:.0f}) {r['type']} {r['orient']} len {r['ln']:.0f} th {r['th']:.0f} g {r['g']} s {r['s']} d {r['d']}")


if __name__ == "__main__":
    main()
