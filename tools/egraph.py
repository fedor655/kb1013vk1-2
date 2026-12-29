"""Global element graph of the chip: the netlist, and tools to hunt shorts.

Nodes are the extracted pieces: (tile, "D", diffusion region), (tile, "M", metal component),
("ROM", chain, segment). Edges say why two pieces are one net:
  contact  metal over a contact window  - the diffusion it reaches
  ghost    diffusion - diffusion across a pale metal "ghost" patch
  stitch   the same piece seen by two neighbouring tiles (overlap middle strip)
  join     manual join from the overrides
  rom      ROM chain end - the diffusion just outside the masked array
  cap      one-side line bridge (extract.py candidate), kept unless it joins two driven nets
  pad      contact on a dark-cut pad (extract.py pad_contacts), kept unless it joins two named nets,
           puts a gate on its own source/drain or a source on its drain (accept_candidates)
  bigwin   a big contact opening the extraction skipped (a long contact bar to a supply rail): the bar's
           bright piece - the metal over it, and - the diffusion around it; judged like "pad" and kept only
           onto a VDD / VSS net
  crumb    a dangling source / drain on a small piece cut off at the gate window's ring - the bigger piece just
           beyond it (add_crumb_links); judged like "pad"
  shadow   two diffusion pieces of one colour facing each other across a pale metal trace the extraction left
           open (add_shadow_links); judged like "pad"
Nets are the connected components. Edges listed in overrides "cut_edges"
([kind or "*", x, y, radius] in global coordinates) are ignored, so a false contact or
ghost bridge can be removed without re-extracting the tile.

Usage (python -I, OPENBLAS_NUM_THREADS=1):
  egraph.py <work> <overrides.json> build        -> <work>/egraph.pkl, <work>/chip_netlist.json
  egraph.py <work> rails [N]                     pieces with the most n / p source-drain terminals
  egraph.py <work> cut L x y L x y [--show K]    minimum edge cut between two points (shorts)
  egraph.py <work> bridges NET [N]               single edges whose removal splits NET in two big parts
"""
import sys, os, json, math, pickle, re
from collections import Counter, defaultdict
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OVL = 192
KINDS = ["contact", "ghost", "stitch", "join", "rom", "mline", "ram", "cap", "pad", "bigwin", "crumb", "shadow", "strip"]


class Graph:
    def __init__(self):
        self.id, self.key = {}, []
        self.E = []                       # (u, v, kind, x, y)

    def node(self, k):
        i = self.id.get(k)
        if i is None:
            i = self.id[k] = len(self.key); self.key.append(k)
        return i

    def edge(self, a, b, kind, x, y):
        self.E.append((self.node(a), self.node(b), kind, float(x), float(y)))


def tiles_of(work):
    return json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]


def make_subpieces(work, tiles, margin, cuts=None, clear=None, clear_d=None):
    """Each tile is trusted only inside its core plus `margin` px: its diffusion regions and
    metal components are cut to that window and split into connected sub-pieces (never
    joining two original labels). A merge a tile makes deep inside its neighbour's core
    (registration differs a little per tile) then no longer leaks into the netlist.
    cuts: [[layer "D"|"M", x1, y1, x2, y2], ...] global segments (2 px wide) removed from the
    layer before the split (false bridges); clear(gx0, gy0, h, w) -> bool mask of metal pixels
    to drop (areas rebuilt from a template, e.g. the RAM array).
    -> tiles/<id>/sub.npz: sreg / smreg (sub-piece per pixel, 0 outside the window),
       oreg / omreg (sub-piece -> original label)"""
    from scipy import ndimage as ndi
    for t in tiles:
        z = np.load(os.path.join(work, "tiles", t["id"], "labels.npz"))
        c = t["core"]; ox, oy = t["ox"], t["oy"]
        res = {}
        for nm_ in ("reg", "mreg"):
            arr = z[nm_]; H, W = arr.shape
            x0, x1 = max(0, c[0] - ox - margin), min(W, c[2] - ox + margin)
            y0, y1 = max(0, c[1] - oy - margin), min(H, c[3] - oy + margin)
            a = arr[y0:y1, x0:x1]; m = a > 0
            lay = "D" if nm_ == "reg" else "M"
            if cuts:
                import cv2
                cm = np.zeros(a.shape, np.uint8)
                for c_ in cuts:              # [L, x1, y1, x2, y2(, note)]
                    l_, cx1, cy1, cx2, cy2 = c_[:5]
                    if l_ != lay: continue
                    p1 = (int(round(cx1 - ox - x0)), int(round(cy1 - oy - y0)))
                    p2 = (int(round(cx2 - ox - x0)), int(round(cy2 - oy - y0)))
                    if max(p1[0], p2[0]) < -4 or min(p1[0], p2[0]) > a.shape[1] + 4: continue
                    if max(p1[1], p2[1]) < -4 or min(p1[1], p2[1]) > a.shape[0] + 4: continue
                    cv2.line(cm, p1, p2, 1, 2)
                m &= cm == 0
            if clear is not None and lay == "M":
                m &= ~clear(x0 + ox, y0 + oy, a.shape[0], a.shape[1])
            if clear_d is not None and lay == "D":       # diffusion rebuilt from a template (the ROM column trees)
                m &= ~clear_d(x0 + ox, y0 + oy, a.shape[0], a.shape[1])
            cc, _ = ndi.label(m)
            base = int(arr.max()) + 1
            code = cc[m].astype(np.int64) * base + a[m]
            uq, inv = np.unique(code, return_inverse=True)
            sv = np.zeros(a.shape, np.int32); sv[m] = inv + 1
            full = np.zeros(arr.shape, np.int32); full[y0:y1, x0:x1] = sv
            res["s" + nm_] = full
            res["o" + nm_] = np.concatenate([[0], uq % base]).astype(np.int32)
        np.savez_compressed(os.path.join(work, "tiles", t["id"], "sub.npz"), **res)


def load_sub(work, tid):
    z = np.load(os.path.join(work, "tiles", tid, "sub.npz"))
    dnet = np.load(os.path.join(work, "tiles", tid, "labels.npz"))["dnet"]
    o = z["oreg"]
    dsub = np.where(o > 0, dnet[np.clip(o, 0, len(dnet) - 1)], -1)
    return dict(sreg=z["sreg"], smreg=z["smreg"], oreg=o, omreg=z["omreg"], dsub=dsub)


def build(work, ov_path):
    G_ = json.load(open(ov_path, encoding="utf-8"))
    tiles = tiles_of(work); by_ij = {(t["i"], t["j"]): t for t in tiles}
    g = Graph(); TR = []; problems = []
    lab = {}
    MARGIN = G_.get("core_margin", 24)
    # RAM macro: false metal bridges cut, the array interior's metal dropped (rebuilt from the template)
    sub_cuts = [list(c_) for c_ in G_.get("sub_cuts", [])]
    clears = []
    if G_.get("ram"):
        sys.path.insert(0, HERE)
        import ramtpl
        sub_cuts += ramtpl.ram_cuts(G_["ram"])
        clears.append(ramtpl.metal_clear)
    # ROM word lines rebuilt as template nets (romtpl.py): the array's word-line metal is dropped
    rom_frame = None
    if G_.get("rom") and G_["rom"].get("wl_template", True):
        sys.path.insert(0, HERE)
        import romtpl
        rom_frame = romtpl.RomFrame(os.path.dirname(HERE), G_["rom"])
        clears.append(rom_frame.metal_clear)
    # ROM column-select trees rebuilt as template keys (romtpl.tie_columns): their box is cleared on both layers
    rom_tree = G_["rom"].get("tree") if (rom_frame is not None and G_["rom"].get("tree")) else None
    clear_d = None
    if rom_tree:
        clears.append(lambda gx0, gy0, h, w: romtpl.tree_clear(rom_frame, gx0, gy0, h, w))
        clear_d = lambda gx0, gy0, h, w: romtpl.tree_clear(rom_frame, gx0, gy0, h, w)
    clear_fn = None
    if clears:
        def clear_fn(gx0, gy0, h, w):
            m = clears[0](gx0, gy0, h, w)
            for f in clears[1:]: m = m | f(gx0, gy0, h, w)
            return m
    make_subpieces(work, tiles, MARGIN, sub_cuts, clear_fn, clear_d)
    # channels of wide transistors missed by the window detector (chan.py): the diffusion
    # sub-pieces are cut along them and the transistors added
    CH = []
    if G_.get("channels", True):
        sys.path.insert(0, HERE)
        from chan import tile_channels
        # overrides "chan_exclude": [[x0, y0, x1, y1, note], ...] - crossunders that look like channels
        chx = [[float(v) for v in b[:4]] for b in G_.get("chan_exclude", [])]
        for t in tiles:
            fn = os.path.join(work, "tiles", t["id"], "sub.npz")
            z = dict(np.load(fn))
            tr_, sreg_, oreg_, _ = tile_channels(work, t, z["sreg"].copy(), z["oreg"], z["smreg"], exclude=chx)
            if not tr_: continue
            z["sreg"], z["oreg"] = sreg_, oreg_
            np.savez_compressed(fn, **z)
            c = t["core"]
            for r in tr_:
                X, Y = r["x"] + t["ox"], r["y"] + t["oy"]
                if c[0] <= X < c[2] and c[1] <= Y < c[3]:
                    CH.append((round(X, 1), round(Y, 1), r["type"], r["orient"], (t["id"], "M", r["g"]),
                               (t["id"], "D", r["s"]), (t["id"], "D", r["d"]), t["id"]))
        problems.append(f"info: {len(CH)} wide-transistor channels added (chan)")

    def labels(t):
        if t["id"] not in lab:
            lab[t["id"]] = load_sub(work, t["id"])
        return lab[t["id"]]

    for t in tiles:
        tn = json.load(open(os.path.join(work, "tiles", t["id"], "netlist.json")))
        tid, ox, oy, c = t["id"], t["ox"], t["oy"], t["core"]
        L_ = labels(t)

        def sub_at(layer, lab_, lx, ly, r):
            """sub-piece of original label lab_ nearest to the local point (within r px)"""
            s_ = L_["sreg"] if layer == "D" else L_["smreg"]; o_ = L_["oreg"] if layer == "D" else L_["omreg"]
            lx, ly = int(round(lx)), int(round(ly))
            ya, yb, xa, xb = max(0, ly - r), min(s_.shape[0], ly + r + 1), max(0, lx - r), min(s_.shape[1], lx + r + 1)
            w_ = s_[ya:yb, xa:xb]
            m_ = (w_ > 0) & (o_[w_] == lab_)
            if not m_.any(): return None
            ys, xs = np.nonzero(m_); k_ = int(((ys + ya - ly) ** 2 + (xs + xa - lx) ** 2).argmin())
            return (tid, layer, int(w_[ys[k_], xs[k_]]))

        for co in tn["contacts"]:
            ds = co["diff"]; lx, ly = co["x"], co["y"]
            ck = 8 if co.get("pad") else 0      # contacts on dark-cut pads are conditional (accept_candidates)
            if co["metal"]:
                mk = sub_at("M", co["metal"], lx, ly, 8)
                if mk is None: continue          # outside this tile's window: the neighbour has it
                for r in ds:
                    dk = sub_at("D", r, lx, ly, 18)
                    if dk: g.edge(mk, dk, ck, lx + ox, ly + oy)
            else:
                dks = [k_ for k_ in (sub_at("D", r, lx, ly, 18) for r in ds) if k_]
                for k_ in dks[1:]: g.edge(dks[0], k_, ck, lx + ox, ly + oy)
        for a, b, x, y in tn.get("ghost", []):
            ka, kb = sub_at("D", a, x, y, 12), sub_at("D", b, x, y, 12)
            if ka and kb: g.edge(ka, kb, 1, x + ox, y + oy)
        for la_, lb_, xa_, ya_, xb_, yb_, cx_, cy_ in tn.get("cand", []):
            if not (c[0] <= cx_ + ox < c[2] and c[1] <= cy_ + oy < c[3]): continue
            ka, kb = sub_at("M", la_, xa_, ya_, 3), sub_at("M", lb_, xb_, yb_, 3)
            if ka and kb and ka != kb: g.edge(ka, kb, 7, cx_ + ox, cy_ + oy)
        for tr in tn["transistors"]:
            x, y = tr["x"] + ox, tr["y"] + oy
            if not (c[0] <= x < c[2] and c[1] <= y < c[3]): continue
            nodes = []
            for e, r in zip(tr["el"], (8, 18, 18)):
                # a source / drain taken through a contact's metal (extract.py probe_contact) lies at
                # that contact, up to ~25 px from the gate's centre
                if e and e[0] == "M" and r == 18: r = 30
                k_ = sub_at(e[0], int(e[1]), tr["x"], tr["y"], r) if e else None
                nodes.append(g.node(k_) if k_ else -1)
            alt = [-1, -1]
            if tr.get("alt"):
                ks = [sub_at("D", int(e[1]), tr["x"], tr["y"], 18) for e in tr["alt"]]
                if all(ks): alt = [g.node(k_) for k_ in ks]
            TR.append([round(x, 1), round(y, 1), tr["type"], tr["orient"], nodes[0], nodes[1], nodes[2],
                       tid + (":tiny" if tr.get("tiny") else ":shift" if tr.get("shifted") else ""), alt[0], alt[1]])
        for pr in tn["problems"]:
            if pr.startswith("info"): continue
            gp = re.sub(r"\((\d+),(\d+)\)", lambda mo: f"({int(mo.group(1)) + ox},{int(mo.group(2)) + oy})", pr)
            m = re.search(r"\((\d+),(\d+)\)", gp)
            if m and not (c[0] <= int(m.group(1)) < c[2] and c[1] <= int(m.group(2)) < c[3]): continue
            problems.append(f"{tid}: {gp}")
        if len(lab) > 12: lab.clear()
    lab.clear()
    for X, Y, ty, orr, kg, ks, kd, tid_ in CH:
        TR.append([X, Y, ty, orr, g.node(kg), g.node(ks), g.node(kd), tid_ + ":chan", -1, -1])
    # stitches, element level, in the band where both windows overlap (core boundary +- MARGIN),
    # row by row so that few label arrays are held at once
    for t in sorted(tiles, key=lambda t: (t["j"], t["i"])):
        for di, dj in ((1, 0), (0, 1)):
            u = by_ij.get((t["i"] + di, t["j"] + dj))
            if not u: continue
            A, B = labels(t), labels(u)
            if di:
                X = t["core"][2]
                x0, x1 = X - MARGIN, X + MARGIN
                y0, y1 = max(t["oy"], t["core"][1] - MARGIN), min(t["oy"] + t["size"], t["core"][3] + MARGIN)
            else:
                Y = t["core"][3]
                y0, y1 = Y - MARGIN, Y + MARGIN
                x0, x1 = max(t["ox"], t["core"][0] - MARGIN), min(t["ox"] + t["size"], t["core"][2] + MARGIN)
            for kind, k in (("D", "sreg"), ("M", "smreg")):
                a = A[k][y0 - t["oy"]:y1 - t["oy"], x0 - t["ox"]:x1 - t["ox"]]
                b = B[k][y0 - u["oy"]:y1 - u["oy"], x0 - u["ox"]:x1 - u["ox"]]
                m = (a > 0) & (b > 0)
                if kind == "D":
                    m &= (A["dsub"][a] >= 0) & (B["dsub"][b] >= 0)
                ys, xs = np.nonzero(m)
                code = a[m].astype(np.int64) * 10_000_000 + b[m].astype(np.int64)
                if not len(code): continue
                uq, inv, cnt = np.unique(code, return_inverse=True, return_counts=True)
                mx, my = np.bincount(inv, xs) / cnt, np.bincount(inv, ys) / cnt
                for q, n_, px, py in zip(uq.tolist(), cnt.tolist(), mx.tolist(), my.tolist()):
                    if n_ >= 6:
                        g.edge((t["id"], kind, q // 10_000_000), (u["id"], kind, q % 10_000_000), 2, x0 + px, y0 + py)
        for k in [k for k in lab if int(k[1:].split("_")[0]) < t["j"]]:
            del lab[k]
    lab.clear()
    # breaks in straight metal lines (dim aluminium over steps / contact frames), see mbridge.py
    if G_.get("mline_bridges", True):
        sys.path.insert(0, HERE)
        from mbridge import tile_bridges, stub_bridges
        nb = ns = nsoft = 0
        for t in tiles:
            for ka, kb, x, y, gl, w, fr, strict in tile_bridges(work, t):
                if strict: g.edge((t["id"], "M", ka), (t["id"], "M", kb), 5, x, y); nb += 1
                else: g.edge((t["id"], "M", ka), (t["id"], "M", kb), 7, x, y); nsoft += 1   # conditional
            if G_.get("stub_bridges", True):
                for ka, kb, x, y in stub_bridges(work, t):        # conditional, like "cap"
                    g.edge((t["id"], "M", ka), (t["id"], "M", kb), 7, x, y); ns += 1
        problems.append(f"info: {nb} metal-line bridges (mbridge), {nsoft} weak ones and {ns} gate-stub joins (conditional)")

    def owner(x, y):
        for t in tiles:
            c = t["core"]
            if c[0] <= x < c[2] and c[1] <= y < c[3]: return t
        return None

    strip_maps = {}

    def strip_at(k_, x, y):
        """the closed bright area of the no-metal photo at (x, y): node key ("STRIP", 0 = strips.npy | 1 = strips_hi.npy, label);
        never the field: where a strip leaked into it at the lower level, the stricter map is taken"""
        if not strip_maps:
            if not os.path.exists(os.path.join(work, "strips.npy")): return None
            sys.path.insert(0, HERE)
            import strips as strips_
            lo_, hi_, _, _, flo_, fhi_ = strips_.load_maps(work); strip_maps[0], strip_maps[1] = (lo_, flo_), (hi_, fhi_)
        xi, yi = int(round(x)), int(round(y))
        for q_ in ((0, 1) if k_ == 0 else (1,)):
            S_, bad_ = strip_maps[q_]
            if not (1 <= yi < S_.shape[0] - 1 and 1 <= xi < S_.shape[1] - 1): return None
            v = np.asarray(S_[yi - 1:yi + 2, xi - 1:xi + 2]).ravel(); v = v[v > 0]
            if len(v) >= 4 and not bad_[int(np.bincount(v).argmax())]: return ("STRIP", q_, int(np.bincount(v).argmax()))
        return None

    def elem_at(layer, x, y):
        if layer == "V": return ("VIRT", int(x), int(y))      # a strip no map shows (named by a point), tied by joins
        if layer in ("S", "H"): return strip_at(0 if layer == "S" else 1, x, y)     # a strip without any extracted piece
        t = owner(x, y)
        if t is None: return None
        L_ = labels(t)
        lx, ly = int(round(x - t["ox"])), int(round(y - t["oy"]))
        arr = L_["smreg"] if layer == "M" else L_["sreg"]
        v = arr[max(0, ly - 1):ly + 2, max(0, lx - 1):lx + 2].ravel(); v = v[v > 0]
        if layer == "D": v = v[L_["dsub"][v] >= 0]
        if not len(v): return None
        return (t["id"], layer, int(np.bincount(v).argmax()))

    for j_ in G_.get("joins", []):            # [L, x1, y1, L, x2, y2(, note)]
        l1, x1, y1, l2, x2, y2 = j_[:6]
        a, b = elem_at(l1, x1, y1), elem_at(l2, x2, y2)
        if a and b: g.edge(a, b, 3, (x1 + x2) / 2, (y1 + y2) / 2)
        else: problems.append(f"join {l1}({x1},{y1})-{l2}({x2},{y2}): nothing there")
    # transistors the extraction missed (read from the photos by hand): terminals as [L, x, y]
    # points; a wide gate window read as diffusion also needs "sub_cuts" along its channel
    for at in G_.get("add_transistors", []):
        ks = [elem_at(*e) for e in (at["g"], at["s"], at["d"])]
        if all(ks):
            TR.append([at["x"], at["y"], at["type"], at.get("orient", "v"), g.node(ks[0]), g.node(ks[1]), g.node(ks[2]),
                       "manual", -1, -1])
        else:
            problems.append(f"add_transistor at ({at['x']},{at['y']}): no piece at terminal(s) "
                            f"{[n for n, k in zip('gsd', ks) if not k]}")
    # gates the extraction found but could not pair (extract.py "no diffusion pair", ~740 chip-wide): its rays
    # start at the edge of the window's bright core, and the dark frame around the core reads as field, so they
    # stop short of the source / drain (seen in the instruction decoder and the plane above it, where every such
    # window cut a strip, e.g. (2858,3734), (3289,4008)).  Looked at again from the window centre on the tile's
    # sub-piece map with a longer reach (overrides "rescue_reach", default 14 px; "rescue_gates": false = off):
    # a pair is two different diffusion sub-pieces on opposite sides, each hit by at least two of three parallel
    # rays; if both axes give one, the shorter is taken.  Type from the tile's well map, gate = the metal at the
    # centre.  Template boxes (ROM, IR, cinv) drop these like other extracted devices.
    if G_.get("rescue_gates", True):
        reach = int(G_.get("rescue_reach", 14)); reach_c = int(G_.get("rescue_reach_contact", 22)); reach_n = int(G_.get("nodiff_reach", 9)); n_res = n_amb = n_nom = 0

        def ray(sreg_, dsub_, lx, ly, dx, dy):
            got = Counter(); dist = {}
            for off in (-2, 0, 2):
                for s_ in range(1, reach + 1):
                    xx, yy = lx + dx * s_ + (off if dy else 0), ly + dy * s_ + (off if dx else 0)
                    if not (0 <= xx < sreg_.shape[1] and 0 <= yy < sreg_.shape[0]): break
                    v = int(sreg_[yy, xx])
                    if v > 0 and dsub_[v] >= 0:
                        got[v] += 1; dist.setdefault(v, s_); break
            if not got: return None, None
            v, cnt = got.most_common(1)[0]
            return (v, dist[v]) if cnt >= 2 else (None, None)
        def metal_piece(smreg_, x, y):
            v = smreg_[max(0, y - 1):y + 2, max(0, x - 1):x + 2].ravel(); v = v[v > 0]
            return int(np.bincount(v).argmax()) if len(v) else None

        def contact_on_ray(wins, lx, ly, dx, dy):
            """the nearest contact opening the ray from (lx, ly) runs into within reach + 4 px: (window, distance)"""
            best = None
            for w_ in wins:
                if dx == 0 and w_["x0"] - 1 <= lx <= w_["x1"]:
                    dist_ = (w_["y0"] - ly) if dy > 0 else (ly - w_["y1"] + 1)
                elif dy == 0 and w_["y0"] - 1 <= ly <= w_["y1"]:
                    dist_ = (w_["x0"] - lx) if dx > 0 else (lx - w_["x1"] + 1)
                else: continue
                if 1 <= dist_ <= reach + 4 and (best is None or dist_ < best[1]): best = (w_, dist_)
            return best
        n_cres = n_thru = n_nodiff = n_nodblk = 0
        for t in tiles:
            tn_ = json.load(open(os.path.join(work, "tiles", t["id"], "netlist.json")))
            fg = tn_.get("failed_gates", [])
            tid, ox, oy, c = t["id"], t["ox"], t["oy"], t["core"]
            fg = [f for f in fg if c[0] <= f[0] + ox < c[2] and c[1] <= f[1] + oy < c[3]]
            wins = [w_ for w_ in tn_["windows"] if w_["type"] == "contact"]
            L_ = labels(t); sreg_, smreg_, dsub_ = L_["sreg"], L_["smreg"], L_["dsub"]
            # a diffusion strip running through a contact opening (the opening is a hole in the diffusion map): the
            # extraction tied only the piece on one side to the contact's metal (e.g. the decoder output at
            # (2765,4099), cut from its continuation above).  Every piece (>= 30 px) touching the opening's box
            # from two opposite sides is tied to the metal at its centre.
            sarea = np.bincount(sreg_.ravel())
            for w_ in wins:
                if w_.get("pad"): continue
                X_, Y_ = w_["cx"] + ox, w_["cy"] + oy
                if not (c[0] <= X_ < c[2] and c[1] <= Y_ < c[3]): continue
                cx_, cy_ = int(round(w_["cx"])), int(round(w_["cy"]))
                v0 = int(sreg_[cy_, cx_])
                if v0 > 0 and dsub_[v0] >= 0: continue          # diffusion under the opening: nothing split
                mk_ = metal_piece(smreg_, cx_, cy_)
                if mk_ is None: continue
                side = {}
                for nm_, dx, dy in (("u", 0, -1), ("d", 0, 1), ("l", -1, 0), ("r", 1, 0)):
                    hits = Counter()
                    for off in (-2, 0, 2):
                        if dy: x_, y_ = cx_ + off, (w_["y0"] - 1 if dy < 0 else w_["y1"])
                        else: x_, y_ = (w_["x0"] - 1 if dx < 0 else w_["x1"]), cy_ + off
                        for s_ in range(0, 5):
                            xx, yy = x_ + dx * s_, y_ + dy * s_
                            if not (0 <= xx < sreg_.shape[1] and 0 <= yy < sreg_.shape[0]): break
                            v = int(sreg_[yy, xx])
                            if v > 0 and dsub_[v] >= 0:
                                if sarea[v] >= 30: hits[v] += 1
                                break
                    if hits: side[nm_] = hits.most_common(1)[0][0]
                pairs_ = [(a_, b_) for a_, b_ in (("u", "d"), ("l", "r")) if a_ in side and b_ in side and side[a_] != side[b_]]
                if not pairs_: continue
                for a_, b_ in pairs_:
                    for k_ in (a_, b_):
                        g.edge((tid, "M", mk_), (tid, "D", side[k_]), 0, X_, Y_)
                n_thru += 1
            # contacts the extraction left unlinked ("no diffusion around it", ~130 chip-wide): mostly the end of a strip
            # whose neck next to the opening is missing from the diffusion map (e.g. (5222,3612), the driver of the
            # decoder's gate line at y ~3616).  The nearest diffusion piece (>= 30 px) hit by at least two of three
            # rays from one side of the opening's box within nodiff_reach = 9 px is linked to the metal at its centre
            # (every link found at 10..12 px went across the field to a neighbouring strip: the contact's own strip was
            # missing from the map further than that, e.g. (1657,1768), (1956,4992), (6561,3014), (6312,4216)).
            # A side is refused when another window (a gate, another contact) lies between the opening and the piece
            # found, overlapping the opening's span: the piece is then beyond a gate (PL bit 0's key at (7021,6514):
            # the left arm of its L-shaped drain under the gate line read as a contact at (7022,6524); its rays went
            # up past the small gate window into the VDD strip and shorted PL bit 0's output line to VDD).
            nod_ = {int(m_.group(1)) for m_ in (re.search(r"contact #(\d+) at \(\d+,\d+\): no diffusion around it", pr_)
                                               for pr_ in tn_["problems"]) if m_}

            def between_(w_, dx, dy, dist):
                for w2_ in tn_["windows"]:
                    if w2_.get("id") == w_.get("id"): continue
                    if dy:
                        if w2_["x1"] <= w_["x0"] or w2_["x0"] >= w_["x1"]: continue
                        a0, a1 = (w_["y0"] - 1 - dist, w_["y0"]) if dy < 0 else (w_["y1"], w_["y1"] + dist + 1)
                        if w2_["y1"] > a0 and w2_["y0"] < a1: return True
                    else:
                        if w2_["y1"] <= w_["y0"] or w2_["y0"] >= w_["y1"]: continue
                        a0, a1 = (w_["x0"] - 1 - dist, w_["x0"]) if dx < 0 else (w_["x1"], w_["x1"] + dist + 1)
                        if w2_["x1"] > a0 and w2_["x0"] < a1: return True
                return False
            for w_ in wins:
                if w_.get("id") not in nod_ or w_.get("pad"): continue
                X_, Y_ = w_["cx"] + ox, w_["cy"] + oy
                if not (c[0] <= X_ < c[2] and c[1] <= Y_ < c[3]): continue
                cx_, cy_ = int(round(w_["cx"])), int(round(w_["cy"]))
                mk_ = metal_piece(smreg_, cx_, cy_)
                if mk_ is None: continue
                best_ = None
                for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
                    hits = Counter(); dist_ = {}
                    for off in (-2, 0, 2):
                        if dy: x_, y_ = cx_ + off, (w_["y0"] - 1 if dy < 0 else w_["y1"])
                        else: x_, y_ = (w_["x0"] - 1 if dx < 0 else w_["x1"]), cy_ + off
                        for s_ in range(0, reach_n + 1):
                            xx, yy = x_ + dx * s_, y_ + dy * s_
                            if not (0 <= xx < sreg_.shape[1] and 0 <= yy < sreg_.shape[0]): break
                            v = int(sreg_[yy, xx])
                            if v > 0 and dsub_[v] >= 0:
                                if sarea[v] >= 30: hits[v] += 1; dist_.setdefault(v, s_)
                                break
                    if hits:
                        v, cnt = hits.most_common(1)[0]
                        if cnt >= 2 and between_(w_, dx, dy, dist_[v]): n_nodblk += 1; continue
                        if cnt >= 2 and (best_ is None or dist_[v] < best_[1]): best_ = (v, dist_[v], (dx, dy))
                if best_ is None: continue
                g.edge((tid, "M", mk_), (tid, "D", best_[0]), 0, X_, Y_)
                n_nodiff += 1
                problems.append(f"info: unlinked contact at ({X_:.0f},{Y_:.0f}) linked to the strip "
                                f"{ {(0, -1): 'up', (0, 1): 'down', (-1, 0): 'left', (1, 0): 'right'}[best_[2]] } "
                                f"at {best_[1]} px")
            if not fg: continue
            well_ = np.load(os.path.join(work, "tiles", tid, "labels.npz"))["well"]
            for f in fg:
                lx, ly = int(round(f[0])), int(round(f[1]))
                mv = smreg_[max(0, ly - 1):ly + 2, max(0, lx - 1):lx + 2].ravel(); mv = mv[mv > 0]
                if not len(mv) and f[7]:
                    # no metal sub-piece right at the centre: the nearest one of the gate's own line (within 8 px)
                    ya, xa = max(0, ly - 8), max(0, lx - 8)
                    w_ = smreg_[ya:ly + 9, xa:lx + 9]; m_ = (w_ > 0) & (L_["omreg"][w_] == f[7])
                    if m_.any():
                        ys, xs = np.nonzero(m_); k_ = int(((ys + ya - ly) ** 2 + (xs + xa - lx) ** 2).argmin())
                        mv = np.array([int(w_[ys[k_], xs[k_]])])
                if not len(mv): n_nom += 1; continue
                (u, du), (d, dd) = ray(sreg_, dsub_, lx, ly, 0, -1), ray(sreg_, dsub_, lx, ly, 0, 1)
                (l, dl), (r, dr) = ray(sreg_, dsub_, lx, ly, -1, 0), ray(sreg_, dsub_, lx, ly, 1, 0)
                pv = u is not None and d is not None and u != d
                ph = l is not None and r is not None and l != r
                if pv and ph:
                    n_amb += 1
                    if du + dd <= dl + dr: ph = False
                    else: pv = False
                gk_ = g.node((tid, "M", int(np.bincount(mv).argmax())))
                if not (pv or ph):
                    # one side diffusion, the opposite side a contact opening: source / drain = the contact's metal
                    # (the decoder outputs' discharge keys on the line 2641 at y ~3881-3921: strip - gate window -
                    # contact on the gate's own line, a p switch the line pulls low through itself)
                    # (the stub between the strip and the window may be missing from the diffusion map, e.g. a pale
                    # speck in it at (5144,3881): the strip side is looked for up to reach_c = 22 px away)
                    got_ = None
                    for dxy in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                        cw_ = contact_on_ray(wins, lx, ly, *dxy)
                        if cw_ is None: continue
                        if {(0, 1): d, (0, -1): u, (1, 0): r, (-1, 0): l}[dxy] is not None: continue
                        a_ = {(0, 1): u, (0, -1): d, (1, 0): l, (-1, 0): r}[dxy]
                        if a_ is None:
                            reach0 = reach
                            reach = reach_c; a_, _ = ray(sreg_, dsub_, lx, ly, -dxy[0], -dxy[1]); reach = reach0
                        if a_ is None: continue
                        mc_ = metal_piece(smreg_, int(round(cw_[0]["cx"])), int(round(cw_[0]["cy"])))
                        if mc_ is None: continue
                        got_ = (a_, mc_, "v" if dxy[0] == 0 else "h"); break
                    if got_ is None: continue
                    TR.append([round(f[0] + ox, 1), round(f[1] + oy, 1), "n" if well_[ly, lx] else "p", got_[2], gk_,
                               g.node((tid, "D", got_[0])), g.node((tid, "M", got_[1])), tid + ":rescued_c", -1, -1])
                    n_cres += 1
                    continue
                s_, d_, orr = (u, d, "v") if pv else (l, r, "h")
                TR.append([round(f[0] + ox, 1), round(f[1] + oy, 1), "n" if well_[ly, lx] else "p", orr,
                           gk_, g.node((tid, "D", s_)), g.node((tid, "D", d_)), tid + ":rescued", -1, -1])
                n_res += 1
        problems.append(f"info: {n_res} unpaired gates rescued (reach {reach} px; {n_amb} paired on both axes, "
                        f"the shorter taken; {n_nom} without metal at the centre), {n_cres} more with a contact "
                        f"as source / drain; {n_thru} contacts tied to the strip pieces on both sides; {n_nodiff} unlinked "
                        f"contacts linked to a strip end within {reach_n} px ({n_nodblk} sides refused: a window in between)")
    # Transistors to drop (overrides "drop_transistors": [[x, y, r(, note)], ...]): every extracted or rescued device
    # within r px of the point ("manual" ones from "add_transistors" are kept; the templates come later); the right
    # device goes to "add_transistors".  E.g. the rescued keys of a right-PLA input inverter whose "contact" side was
    # a false pad on the input column itself (gate on its own drain).
    for dx_, dy_, dr_, *_ in G_.get("drop_transistors", []):
        n0_ = len(TR)
        TR[:] = [t_ for t_ in TR if str(t_[7]) == "manual" or (t_[0] - dx_) ** 2 + (t_[1] - dy_) ** 2 > dr_ ** 2]
        if len(TR) == n0_: problems.append(f"drop_transistors ({dx_},{dy_}): no device within {dr_} px")
        else: problems.append(f"info: drop_transistors ({dx_},{dy_}): {n0_ - len(TR)} device(s) dropped")
    for bx_ in G_.get("drop_boxes", []):     # [x0, y0, x1, y1, type or "*"(, note)]: every extracted device inside ("manual" ones kept)
        n0_ = len(TR)
        TR[:] = [t_ for t_ in TR if str(t_[7]) == "manual" or not (bx_[0] <= t_[0] <= bx_[2] and bx_[1] <= t_[1] <= bx_[3] and bx_[4] in ("*", t_[2]))]
        problems.append(f"{'info: ' if len(TR) < n0_ else ''}drop_boxes {bx_[:5]}: {n0_ - len(TR)} device(s) dropped")
    # a device read by hand replaces whatever the extraction guessed at the same window (a twin with other terminals made
    # accept_candidates see two driven nets and refuse the bridge of a broken line, e.g. at (9001,2326))
    hand_ = np.array([(t_[0], t_[1]) for t_ in TR if str(t_[7]) == "manual"], float).reshape(-1, 2); n0_ = len(TR)
    if len(hand_): TR[:] = [t_ for t_ in TR if str(t_[7]) == "manual" or np.abs(hand_ - (t_[0], t_[1])).max(1).min() > 3.2]
    problems.append(f"info: {n0_ - len(TR)} extracted devices dropped beside a device read by hand")
    # MOS capacitors (overrides "caps": [["pt", x, y, r(, note)], ["box", x0, y0, x1, y1, type(, note)], ...]): a thin-oxide
    # window that lies inside a continuous diffusion strip (the strip runs on under it, no "ears" of the dark frame beyond the
    # strip's edges) stores the charge of a dynamic node; it is no transistor.  The device goes, the strip pieces on both
    # sides become one net, and the netlist lists the plate pair under "caps".  Works on "manual" devices as well.
    CAPS = []
    for wb_ in G_.get("wires", []):          # [x, y, r(, note)]: no device there, the diffusion runs through (a metal line crosses it)
        n0_ = len(TR); keep_ = []
        for t_ in TR:
            if (t_[0] - wb_[0]) ** 2 + (t_[1] - wb_[1]) ** 2 > wb_[2] ** 2: keep_.append(t_); continue
            if t_[5] >= 0 and t_[6] >= 0: g.E.append((t_[5], t_[6], 3, float(t_[0]), float(t_[1])))
        TR[:] = keep_
        problems.append(f"{'info: ' if len(TR) < n0_ else ''}wires ({wb_[0]},{wb_[1]}): {n0_ - len(TR)} false device(s) turned into a wire")
    for cb_ in G_.get("caps", []):
        if cb_[0] == "new":                  # ["new", x, y, type, [L, x, y] plate, [L, x, y] strip(, note)]: a window no device was read at
            a_, b_ = elem_at(*cb_[4]), elem_at(*cb_[5])
            if a_ and b_: CAPS.append([cb_[1], cb_[2], cb_[3], g.node(a_), g.node(b_)]); problems.append(f"info: capacitor added at ({cb_[1]},{cb_[2]})")
            else: problems.append(f"caps new ({cb_[1]},{cb_[2]}): nothing at the {'plate' if not a_ else 'strip'}")
            continue
        n0_ = len(CAPS); keep_ = []
        for t_ in TR:
            hit_ = ((t_[0] - cb_[1]) ** 2 + (t_[1] - cb_[2]) ** 2 <= cb_[3] ** 2) if cb_[0] == "pt" else \
                   (cb_[1] <= t_[0] <= cb_[3] and cb_[2] <= t_[1] <= cb_[4] and t_[2] == cb_[5])
            if not hit_: keep_.append(t_); continue
            CAPS.append([t_[0], t_[1], t_[2], t_[4], t_[5]])
            if t_[5] >= 0 and t_[6] >= 0: g.E.append((t_[5], t_[6], 3, float(t_[0]), float(t_[1])))
        TR[:] = keep_
        problems.append(f"{'info: ' if len(CAPS) > n0_ else ''}caps {cb_[:6]}: {len(CAPS) - n0_} device(s) turned into capacitors")
    # Strips (strips.py): a closed bright area of the no-metal photo is one conductor.  The extraction broke many strips where a
    # metal line crosses them or where they turn under the metal, and left the far end (a gate's source / drain) without a
    # net.  All pieces inside one such area are tied together.  Overrides "strips": false = off.
    halo_nodes = set()
    if G_.get("strips", True) and os.path.exists(os.path.join(work, "strips.npy")):
        sys.path.insert(0, HERE)
        import strips as strips_
        wp_ = []
        for t in tiles:
            c = t["core"]
            for w_ in json.load(open(os.path.join(work, "tiles", t["id"], "netlist.json")))["windows"]:
                X_, Y_ = w_["cx"] + t["ox"], w_["cy"] + t["oy"]
                if c[0] <= X_ < c[2] and c[1] <= Y_ < c[3]: wp_.append((X_, Y_))
        wp_ += [(t_[0], t_[1]) for t_ in TR]

        def lab1_(t):
            L_ = labels(t)
            if len(lab) > 4:
                for k in [k for k in lab if k != t["id"]]: del lab[k]
            return L_
        halo_ = {g.id[k_]: v_ for d_ in (strips_.halos(work, tiles, lab1_), strips_.never_closed(work, tiles, lab1_)) for k_, v_ in d_.items() if k_ in g.id}
        E_ = np.array(g.E, np.float64).reshape(-1, 5); skip_ = np.zeros(len(E_), bool)      # links that go later (see "cross", "gatewin", "cut_edges", "drop_pieces")
        for x_, y_, r_, *_ in list(G_.get("cross", [])) + list(G_.get("gatewin", [])):
            skip_ |= np.isin(E_[:, 2], (0, 8, 9)) & ((E_[:, 3] - x_) ** 2 + (E_[:, 4] - y_) ** 2 <= r_ * r_)
        for k_, x_, y_, r_, *_ in G_.get("cut_edges", []):
            skip_ |= ((E_[:, 2] == KINDS.index(k_)) if k_ != "*" else True) & ((E_[:, 3] - x_) ** 2 + (E_[:, 4] - y_) ** 2 <= r_ * r_)
        gone_ = [g.id[k_] for k_ in (elem_at(*d_[:3]) for d_ in G_.get("drop_pieces", [])) if k_ in g.id]
        skip_ |= np.isin(E_[:, 0], gone_) | np.isin(E_[:, 1], gone_)
        n_st = strips_.fill_terminals(TR, g, work, skip=skip_, halo=set(halo_) | set(gone_), log=problems)
        for sx_, sy_, sq_, l_, x2_, y2_, *_ in G_.get("side_ties", []):     # [x, y, "s" | "d", L, x2, y2(, note)]: that side of the device at (x, y) lies on this strip
            near_ = sorted(((t_[0] - sx_) ** 2 + (t_[1] - sy_) ** 2, i_) for i_, t_ in enumerate(TR)); k_ = elem_at(l_, x2_, y2_)
            if not near_ or near_[0][0] > 9 or k_ is None: problems.append(f"side_ties ({sx_},{sy_}) {sq_}: {'no strip' if k_ is None else 'no device'} there"); continue
            t_ = TR[near_[0][1]]; q_ = 5 if sq_ == "s" else 6
            if t_[q_] < 0: t_[q_] = g.node(k_)
            else: g.edge(g.key[t_[q_]], k_, 3, float(sx_), float(sy_))
        n_sp, n_sc, msg_ = strips_.tie_strip_nodes(work, tiles, lab1_, g, elem_at)
        problems.extend(msg_)
        problems.append(f"info: strips beside the windows: {n_st[0]} missing sources / drains, {n_st[1]} reflections replaced, {n_st[2]} scraps tied; "
                        f"{n_sp} pieces and {n_sc} contacts tied to the strips used")
        print(f"strip nodes: {n_st[0]} terminals filled, {n_st[1]} reflections replaced, {n_st[2]} scraps tied; {n_sp} pieces, {n_sc} contacts tied")
        sl_, span_ = strips_.links(work, tiles, lab1_, wp_)
        for a_, b_, x_, y_ in sl_: g.edge(a_, b_, KINDS.index("strip"), float(x_), float(y_))
        problems.append(f"info: strips: {len(sl_)} piece links inside closed strips, {len(span_)} pieces span two strips")
        term_ = {t_[q_] for t_ in TR for q_ in (5, 6)}; n_h = 0
        for i_, v_ in halo_.items():
            if i_ in term_: problems.append(f"halo piece {g.key[i_]} is a source / drain: kept"); continue
            halo_nodes.add(i_); n_h += 1
        problems.append(f"info: halos: {n_h} reflections dropped")
        print(f"strips: {len(sl_)} links; halos dropped: {n_h}")
    # Transistor types by the colour around the gate.  extract.py types a transistor by the pure n+ / p+ pixels of its
    # own source and drain regions (type_by "color"); when both are crumbs of a few px at the window's outline, a pale
    # speck of p+ colour decides: the n keys in the olive n+ columns of the RAM column periphery (y ~2830-3080, e.g.
    # (2790, 2894): source 17 px of p+ colour, drain 17 px, 13 of them n+) came out p, and the rescue above types by the
    # well map, which is empty in 42 of the 63 tiles (all "p").  A box of (2 retype_r + 1)^2 px at the gate centre: when
    # >= retype_share of its pure-colour pixels (at least retype_min) are of the other type, the type is flipped.  The
    # templates (ROM, RAM, IR, CINV) come later and keep their own types; "manual" devices are kept.  An untyped
    # transistor ("?") takes the majority colour on the same terms.  Overrides "retype_color": false = off.
    if G_.get("retype_color", True):
        import cv2
        rr_ = int(G_.get("retype_r", 15)); rsh_ = float(G_.get("retype_share", 0.85)); rmin_ = int(G_.get("retype_min", 150))
        flips_ = Counter()
        for t in tiles:
            tid, ox, oy, c = t["id"], t["ox"], t["oy"], t["core"]
            mine_ = [t_ for t_ in TR if str(t_[7]) != "manual" and c[0] <= t_[0] < c[2] and c[1] <= t_[1] < c[3]]
            if not mine_: continue
            pc_ = np.load(os.path.join(work, "tiles", tid, "labels.npz"))["pc"]
            In_ = cv2.integral((pc_ == 2).astype(np.uint8)); Ip_ = cv2.integral((pc_ == 4).astype(np.uint8))
            H_, W_ = pc_.shape; del pc_
            for t_ in mine_:
                x_, y_ = int(round(t_[0] - ox)), int(round(t_[1] - oy))
                a_, b_ = max(0, x_ - rr_), max(0, y_ - rr_)
                c_, d_ = min(W_, x_ + rr_ + 1), min(H_, y_ + rr_ + 1)
                nn_ = int(In_[d_, c_] - In_[b_, c_] - In_[d_, a_] + In_[b_, a_])
                pp_ = int(Ip_[d_, c_] - Ip_[b_, c_] - Ip_[d_, a_] + Ip_[b_, a_])
                if nn_ + pp_ < rmin_: continue
                if t_[2] in ("n", "p"):
                    if (pp_ if t_[2] == "n" else nn_) < rsh_ * (nn_ + pp_): continue
                    new_ = "p" if t_[2] == "n" else "n"
                else:                                   # untyped ("?"): the clear majority colour
                    if max(nn_, pp_) < rsh_ * (nn_ + pp_): continue
                    new_ = "n" if nn_ > pp_ else "p"
                problems.append(f"info: transistor ({t_[0]},{t_[1]}) {t_[7]} retyped {t_[2]} -> {new_} "
                                f"(n+ {nn_} px, p+ {pp_} px around the gate)")
                flips_[t_[2] + "->" + new_] += 1; t_[2] = new_
            del In_, Ip_
        problems.append(f"info: {sum(flips_.values())} transistors retyped by the colour around the gate "
                        f"(box {2 * rr_ + 1} px, share {rsh_}, min {rmin_} px): {dict(flips_)}")
        print(f"retyped by the colour around the gate: {dict(flips_)}")
    # Big contact openings.  extract.py skips a bright opening of over 500 px that is thicker than bar_max_thick (8 px)
    # as "not a window", and the long contact bars to the supply rails are that big: the comb cells of the instruction-
    # decoder control row (a 75 x 13 px bar under the VSS rail at y ~3200, three n strips hanging from it - the middle
    # one the source of a 920-gated key, e.g. x 3082-3157), the source bars between the fingers of the wide drivers
    # (15 x 88 px under VSS at x ~1735, y 4574-6727), the row of 121 x 22 px bars under VSS at y ~2800.  The bar stays
    # a bright diffusion piece that nothing links, and the strips around it float.  A D sub-piece of 400..2600 px, at
    # least 9 px thick, bright and pale on the no-metal photo (mean L >= 150, A <= 122, like the contact cuts), ringed
    # by the dark oxide step (>= 60 % of a 2 px ring), >= 75 % under one metal sub-piece and linked to nothing but its
    # own copies in the neighbour tiles is taken as a contact: conditional "bigwin" links to that metal and to the
    # diffusion pieces within bigwin_reach (6) px of it (>= 4 px of border; the end strips of a comb are 5 px away,
    # past the rounded ear of the opening), accepted only onto a named VDD / VSS net (accept_candidates).
    # The lower size limit is bigwin_min_px (default 300 since ram84: the 35 x 12 px opening under VDD at (2983,3405)
    # in the decoder's control row, 359 px, feeds the drain of two p pull-ups).
    # Overrides "big_windows": false = off.
    if G_.get("big_windows", True):
        import cv2
        from scipy import ndimage as ndi
        BW = KINDS.index("bigwin"); bw_reach = int(G_.get("bigwin_reach", 6))
        bw_min = int(G_.get("bigwin_min_px", 300))
        linked = set()
        for u_, v_, kd, *_ in g.E:
            if kd not in (KINDS.index("stitch"), KINDS.index("strip")): linked.add(u_); linked.add(v_)
        for t_ in TR:
            for k in (4, 5, 6):
                if t_[k] >= 0: linked.add(t_[k])
        n_bw = n_bwl = 0
        k5_ = np.ones((5, 5), np.uint8); kr_ = np.ones((2 * bw_reach + 1, 2 * bw_reach + 1), np.uint8)
        for t in tiles:
            tid, ox, oy, c = t["id"], t["ox"], t["oy"], t["core"]
            L_ = labels(t); sreg_, smreg_, dsub_ = L_["sreg"], L_["smreg"], L_["dsub"]
            Lb = Ab = None
            for v, sl in enumerate(ndi.find_objects(sreg_), 1):
                if sl is None: continue
                y0, y1, x0, x1 = sl[0].start, sl[0].stop, sl[1].start, sl[1].stop
                if min(y1 - y0, x1 - x0) < 9 or (y1 - y0) * (x1 - x0) < bw_min: continue
                cx, cy = (x0 + x1 - 1) / 2 + ox, (y0 + y1 - 1) / 2 + oy
                if not (c[0] <= cx < c[2] and c[1] <= cy < c[3]): continue
                m = sreg_[sl] == v; n = int(m.sum())
                if not (bw_min <= n <= 2600): continue
                if g.id.get((tid, "D", v)) in linked: continue
                mv = smreg_[sl][m]; mv = mv[mv > 0]
                if len(mv) < 0.75 * n: continue
                mk, mc = Counter(mv.tolist()).most_common(1)[0]
                if mc < 0.75 * n: continue
                if Lb is None:
                    nm_ = cv2.imread(os.path.join(work, "tiles", tid, "nm.png"))
                    lab_ = cv2.cvtColor(cv2.GaussianBlur(nm_, (3, 3), 0.8), cv2.COLOR_BGR2LAB).astype(np.float32)
                    Lb, Ab = lab_[..., 0], lab_[..., 1]; del nm_, lab_
                Lm, Am = float(Lb[sl][m].mean()), float(Ab[sl][m].mean())
                if Lm < 150 or Am > 122: continue
                Y0, Y1 = max(0, y0 - bw_reach - 1), min(sreg_.shape[0], y1 + bw_reach + 1)
                X0, X1 = max(0, x0 - bw_reach - 1), min(sreg_.shape[1], x1 + bw_reach + 1)
                comp_ = (sreg_[Y0:Y1, X0:X1] == v).astype(np.uint8)
                ring_ = cv2.dilate(comp_, k5_).astype(bool) & ~comp_.astype(bool)
                rf = float((Lb[Y0:Y1, X0:X1][ring_] < 100).mean()) if ring_.any() else 0.0
                if rf < 0.6: continue
                near_ = cv2.dilate(comp_, kr_).astype(bool) & ~comp_.astype(bool)
                sv_ = sreg_[Y0:Y1, X0:X1]
                nb_ = Counter(int(q) for q in sv_[near_] if q > 0 and q != v and dsub_[q] >= 0)
                nbs = [w for w, k in nb_.items() if k >= 4]
                g.edge((tid, "D", v), (tid, "M", int(mk)), BW, cx, cy)
                for w in nbs:
                    ys, xs = np.nonzero(near_ & (sv_ == w))
                    g.edge((tid, "D", v), (tid, "D", w), BW, xs.mean() + X0 + ox, ys.mean() + Y0 + oy)
                n_bw += 1; n_bwl += 1 + len(nbs)
                problems.append(f"info: big contact opening ({cx:.0f},{cy:.0f}) {x1 - x0}x{y1 - y0} px, {n} px, "
                                f"L {Lm:.0f} A {Am:.0f}, ring {rf:.2f}: metal + {len(nbs)} diffusion pieces")
            lab.pop(tid, None)
        lab.clear()
        problems.append(f"info: {n_bw} big contact openings (bars the extraction skipped), {n_bwl} conditional "
                        f"bigwin links (reach {bw_reach} px)")
        print(f"big contact openings: {n_bw}, links {n_bwl}")
    # Contact bars named in the overrides ("contact_bars": [[x0, y0, x1, y1(, note)], ...] = the opening's box): long
    # contact openings under a supply rail that the extraction split into small pale / grey bits or did not see at
    # all, so the rule above misses them.  E.g. the VDD bar of the lower right PLA (x 7440-7452, y 5048-6048, under
    # VDD 97): the p+ rows of its product terms start at the bar's edge (x ~7457) and all floated (barscan.py lists
    # such bars: diffusion in no net under rail metal).  Per tile, the metal sub-piece covering most of the box gets
    # conditional "bigwin" links to every diffusion sub-piece with >= 4 px inside the box grown by bigwin_reach px
    # (only the tile's core is looked at); accepted only onto a named VDD / VSS net, and the wrong-type rule keeps
    # n-dominated nets off VDD (accept_candidates).
    if G_.get("contact_bars"):
        BW = KINDS.index("bigwin"); bw_reach = int(G_.get("bigwin_reach", 6))
        for bx0, by0, bx1, by1, *_ in G_["contact_bars"]:
            n_l = n_t = 0
            for t in tiles:
                tid, ox, oy, c = t["id"], t["ox"], t["oy"], t["core"]
                gx0, gy0 = max(bx0 - bw_reach, c[0]), max(by0 - bw_reach, c[1])
                gx1, gy1 = min(bx1 + bw_reach, c[2] - 1), min(by1 + bw_reach, c[3] - 1)
                if gx0 > gx1 or gy0 > gy1: continue
                L_ = labels(t); sreg_, smreg_, dsub_ = L_["sreg"], L_["smreg"], L_["dsub"]
                H_, W_ = sreg_.shape
                ax0, ay0 = max(0, int(bx0 - ox)), max(0, int(by0 - oy))
                ax1, ay1 = min(W_, int(bx1 - ox) + 1), min(H_, int(by1 - oy) + 1)
                mv = smreg_[ay0:ay1, ax0:ax1] if (ax0 < ax1 and ay0 < ay1) else np.zeros(0, int)
                mv = mv[mv > 0]
                if not len(mv):
                    problems.append(f"contact bar ({bx0},{by0})-({bx1},{by1}): no metal in tile {tid}")
                    continue
                mk = int(Counter(mv.tolist()).most_common(1)[0][0])
                lx0, ly0, lx1, ly1 = int(gx0 - ox), int(gy0 - oy), int(gx1 - ox) + 1, int(gy1 - oy) + 1
                sv = sreg_[ly0:ly1, lx0:lx1]
                for w, k in Counter(int(q) for q in sv[sv > 0].tolist() if dsub_[q] >= 0).items():
                    if k < 4: continue
                    ys, xs = np.nonzero(sv == w)
                    g.edge((tid, "D", w), (tid, "M", mk), BW, xs.mean() + lx0 + ox, ys.mean() + ly0 + oy)
                    n_l += 1
                n_t += 1
                lab.pop(tid, None)
            problems.append(f"info: contact bar ({bx0},{by0})-({bx1},{by1}): {n_l} conditional bigwin links "
                            f"in {n_t} tiles")
            print(f"contact bar ({bx0},{by0})-({bx1},{by1}): {n_l} links in {n_t} tiles")
        lab.clear()
    # ROM macro (array masked out of the generic extraction, read by rom_extract.py)
    rom = G_.get("rom"); rom_names = []
    if rom:
        base = os.path.dirname(HERE)
        gr = json.load(open(os.path.join(base, rom["grid"])))
        bits = np.load(os.path.join(base, rom["bits"]))
        cross = gr["crossings"]; R, Cn = bits.shape; pad = rom.get("pad", 10)
        for c in range(Cn):
            xa, ya = cross[0][c]; xb, yb = cross[-1][c]
            ln = math.hypot(xb - xa, yb - ya); ux, uy = (xb - xa) / ln, (yb - ya) / ln
            top = None if rom_tree else elem_at("D", xa - ux * (pad + 5), ya - uy * (pad + 5))
            bot = ("ROMB", c // 30) if rom_tree else elem_at("D", xb + ux * (pad + 5), yb + uy * (pad + 5))
            seg = 0
            if top: g.edge(top, ("ROM", c, 0), 4, xa, ya - pad)
            elif not rom_tree: problems.append(f"rom chain {c}: no diffusion above the array at ({xa:.0f},{ya:.0f})")
            for r in range(R):
                if not bits[r, c]: continue
                x, y = cross[r][c]
                if rom_frame is not None:
                    gk = ("ROM", "WL", r)
                else:
                    gk = None
                    for kk in (0, 3, -3, 6, -6, 9, -9):
                        for j in (0, 2, -2):
                            gk = gk or elem_at("M", x + kk * uy + j * ux, y - kk * ux + j * uy)
                    if gk is None: problems.append(f"rom ({r},{c}) at ({x:.0f},{y:.0f}): no word-line metal")
                TR.append([round(x, 1), round(y, 1), rom.get("type", "p"), "v",
                           g.node(gk) if gk else -1, g.node(("ROM", c, seg)), g.node(("ROM", c, seg + 1)), "ROM"])
                seg += 1
            if bot: g.edge(("ROM", c, seg), bot, 4, xb, yb + pad)
            else: problems.append(f"rom chain {c}: no diffusion below the array at ({xb:.0f},{yb:.0f})")
        if rom_frame is not None:
            romtpl.tie_wordlines(rom_frame, g, elem_at, problems, TR)
            for r in range(R): rom_names.append((("ROM", "WL", r), f"ROM_WL{r}"))
        if rom_tree:
            rom_names += romtpl.tie_columns(rom_frame, g, elem_at, problems, TR, rom_tree)
        if rom_frame is not None and rom.get("bottom"):
            rom_names += romtpl.tie_bottom(rom_frame, g, elem_at, problems, TR, rom["bottom"])
        if rom_frame is not None and rom.get("selinv"):
            rom_names += romtpl.tie_selinv(rom_frame, g, elem_at, problems, TR, rom["selinv"])
    # RAM macro (ramtpl.py): the array is rebuilt from the bit-cell template; inside it the
    # extracted transistors are dropped and contact / ghost / line-bridge edges ignored
    ram_inside = None
    if G_.get("ram"):
        sys.path.insert(0, HERE)
        from ramtpl import ram_macro
        ram_inside = ram_macro(work, G_["ram"], g, TR, elem_at, problems)
        lab.clear()
    # instruction-register cells (irtpl.py): devices rebuilt from the template, contact / pad edges
    # inside the cell boxes ignored (the extraction read four gate windows per cell as contacts)
    ir_inside = None
    if G_.get("ir"):
        sys.path.insert(0, HERE)
        import irtpl
        ir_inside = irtpl.tie_ir(g, elem_at, problems, TR, G_["ir"])
    # complement inverters of the decoder rows (cinvtpl.py): same treatment (key windows read as contacts)
    cinv_inside = None
    if G_.get("cinv"):
        sys.path.insert(0, HERE)
        import cinvtpl
        cinv_inside = cinvtpl.tie_cinv(g, elem_at, problems, TR, G_["cinv"])
    for rx, ry, rr, rtype, *_ in G_.get("retype", []):     # [x, y, radius, type, note]: a mistyped device
        hit = [t for t in TR if (t[0] - rx) ** 2 + (t[1] - ry) ** 2 <= rr * rr]
        for t in hit: t[2] = rtype
        if len(hit) != 1: problems.append(f"retype ({rx},{ry}) r {rr}: {len(hit)} transistors")
    names = []
    for k, nname in rom_names: names.append((g.node(k), nname))
    for nname, pts in G_.get("names", {}).items():
        for l, x, y in pts:
            k = elem_at(l, x, y)
            if k: names.append((g.node(k), nname))
            else: problems.append(f"name {nname} at {l}({x},{y}): nothing there")
    cuts = [tuple(c_[:4]) for c_ in G_.get("cut_edges", [])]     # [kind or "*", x, y, radius(, note)]
    drop_nodes = set()
    for L_, x_, y_, *_ in G_.get("drop_pieces", []):     # [L, x, y(, note)]: a false piece (a dark frame
        k_ = elem_at(L_, x_, y_)                         # read as diffusion, a sliver): all its edges cut
        if k_ is None or k_ not in g.id:
            problems.append(f"drop_pieces {L_}({x_},{y_}): nothing there"); continue
        drop_nodes.add(g.id[k_])
    drop_nodes |= halo_nodes
    removed = np.zeros(len(g.E), bool)
    for i, (u_, v_, kd, x, y) in enumerate(g.E):
        if u_ in drop_nodes or v_ in drop_nodes:
            removed[i] = True
            continue
        if ram_inside is not None and kd in (0, 1, 5, 8, 9) and ram_inside(x, y):
            removed[i] = True
            continue
        if ir_inside is not None and kd in (0, 8, 9) and ir_inside(x, y):
            removed[i] = True
            continue
        if cinv_inside is not None and kd in (0, 8, 9) and cinv_inside(x, y):
            removed[i] = True
            continue
        if rom_frame is not None and kd in (0, 1, 5, 7, 8, 9) and (rom_frame.inside(x, y) or
                                                                (rom_tree and romtpl.in_tree(rom_frame, x, y))):
            removed[i] = True
            continue
        for ck, cx, cy, cr in cuts:
            if (ck == "*" or KINDS.index(ck) == kd) and (x - cx) ** 2 + (y - cy) ** 2 <= cr * cr:
                removed[i] = True
    # False contacts (overrides "cross": [[x, y, r(, note)], ...]): the pale patch where a metal line crosses a diffusion strip was
    # read as a contact opening (no dark frame on the sides where the strip goes on).  The links between metal and diffusion
    # there go, the diffusion pieces they reached stay one strip.  "gatewin": [[x, y, r(, note)], ...]: the opening is a gate, not
    # a contact: the links go and the pieces stay apart (the device itself comes from "add_transistors").
    xl_ = [(float(c_[0]), float(c_[1]), float(c_[2]), True) for c_ in G_.get("cross", [])] + \
          [(float(c_[0]), float(c_[1]), float(c_[2]), False) for c_ in G_.get("gatewin", [])]
    if xl_:
        CK_ = {KINDS.index(k_) for k_ in ("contact", "pad", "bigwin")}; hit_ = defaultdict(set); n_x = Counter()
        E_ = np.array(g.E, np.float64).reshape(-1, 5); ok_ = np.isin(E_[:, 2].astype(int), list(CK_))
        for q_, (cx, cy, cr, thru) in enumerate(xl_):
            for i in np.nonzero(ok_ & ((E_[:, 3] - cx) ** 2 + (E_[:, 4] - cy) ** 2 <= cr * cr))[0]:
                removed[i] = True; n_x[q_] += 1
                if thru:
                    for u_ in (int(E_[i, 0]), int(E_[i, 1])):
                        k_ = g.key[u_]
                        if isinstance(k_, tuple) and len(k_) == 3 and k_[1] == "D": hit_[q_].add(u_)
        add_ = []
        for q_, ns_ in hit_.items():
            ns_ = sorted(ns_)
            for b_ in ns_[1:]: add_.append((ns_[0], b_, KINDS.index("join"), xl_[q_][0], xl_[q_][1]))
        g.E.extend(add_); removed = np.concatenate([removed, np.zeros(len(add_), bool)])
        for q_, x_ in enumerate(xl_):
            if not n_x[q_]: problems.append(f"{'cross' if x_[3] else 'gatewin'} ({x_[0]},{x_[1]}): no contact link there")
        problems.append(f"info: false contacts: {sum(n_x.values())} links removed at {len(n_x)} of {len(xl_)} places, {len(add_)} strip joins")
        print(f"false contacts: {sum(n_x.values())} links removed at {len(n_x)} of {len(xl_)} places")
    D = dict(key=g.key, E=np.array(g.E, np.float64).reshape(-1, 5), removed=removed, TR=TR, names=names,
             problems=problems, cuts=cuts, cap_trust=G_.get("cap_trust_boxes", []), caps=CAPS)
    if G_.get("repair_shorts", True):
        cut_rim_slivers(D, work, tiles)     # before the conditional links: a sliver joins two pads
    if G_.get("crumb_links", True):
        add_crumb_links(D, work, tiles, int(G_.get("crumb_area", 60)), int(G_.get("crumb_gap", 3)))
    if G_.get("shadow_links", True):
        add_shadow_links(D, work, tiles, int(G_.get("shadow_gap", 6)), int(G_.get("shadow_run", 3)))
    accept_candidates(D)
    nsw = fix_orientation(D)
    problems.append(f"info: {nsw} ambiguous gates re-oriented so that neither source nor drain dangles")
    if G_.get("repair_shorts", True):
        repair_shorts(D, work, tiles)
    pickle.dump(D, open(os.path.join(work, "egraph.pkl"), "wb"))
    return D


def piece_areas(work, tiles):
    """pixel area of every sub-piece: {(tile, "D"|"M", label): area}"""
    ar = {}
    for t in tiles:
        z = np.load(os.path.join(work, "tiles", t["id"], "sub.npz"))
        for L_, nm_ in (("D", "sreg"), ("M", "smreg")):
            bc = np.bincount(z[nm_].ravel())
            for lb in np.nonzero(bc)[0]:
                if lb: ar[(t["id"], L_, int(lb))] = int(bc[lb])
    return ar


def piece_thickness(work, tiles, keys, cache):
    """largest distance (px) from the edge inside any of the given diffusion sub-pieces"""
    import cv2
    tt = {t["id"]: t for t in tiles}
    th = 0.0
    for k in keys:
        s = np.load(os.path.join(work, "tiles", k[0], "sub.npz"))["sreg"]
        ys, xs = np.nonzero(s == int(k[2]))
        if len(xs) == 0: continue
        sub = np.pad((s[ys.min():ys.max() + 1, xs.min():xs.max() + 1] == int(k[2])).astype(np.uint8), 1)
        del s
        th = max(th, float(cv2.distanceTransform(sub, cv2.DIST_L2, 3).max()))
    return th


def cut_rim_slivers(D, work, tiles, sliver_area=100, rim_dist=(20, 30), pad_sliver_area=200, halo_area=360, halo_thick=4.2):
    """Pass 0 of repair_shorts, run before the conditional links are judged: a small diffusion piece
    without terminals whose only links are two contacts (plain or on pads) 20-29 px apart to two
    different metal pieces is the bright halo between their dark frames (the lens between two
    neighbouring pads of a column). Left in place it joined the pads' lines while they were judged.
    Between two dark-cut pads the halo may take part of their rims too (140 px at (3428,855), it put the
    middle node of an n chain on VDD): up to pad_sliver_area there. A piece in the overlap of two
    tiles is one piece seen twice (stitch edges), and so is each contact on it: judged as one."""
    ar = piece_areas(work, tiles)
    w = terminal_weights(D)
    E = D["E"]; key = D["key"]; rem = D["removed"]
    ST = KINDS.index("stitch"); ck = (KINDS.index("contact"), KINDS.index("pad"))
    par = {}; _subc = {}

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
        else:
            inc[u].append(i); inc[v].append(i)
    groups = defaultdict(list)
    for n in range(len(key)):
        kk = key[n]
        if isinstance(kk, tuple) and len(kk) == 3 and kk[1] in ("D", "M"): groups[find(n)].append(n)
    n_rim = 0
    for g_, members in groups.items():
        k0 = key[members[0]]
        if k0[1] != "D": continue
        if any(w[n] != [0, 0, 0] for n in members): continue
        area = max(ar.get(key[n], 10 ** 9) for n in members)
        if area > pad_sliver_area: continue
        links = [i for n in members for i in inc[n]]
        if not links or any(int(E[i, 2]) not in ck for i in links): continue
        at = defaultdict(set)              # contact place -> metal groups / edge kinds there
        kinds_at = defaultdict(set)
        for i in links:
            u, v = int(E[i, 0]), int(E[i, 1])
            o = v if find(u) == g_ else u
            pos = (round(float(E[i, 3])), round(float(E[i, 4])))
            at[pos].add(find(o)); kinds_at[pos].add(int(E[i, 2]))
        if len(at) != 2: continue
        (pa, ma), (pb, mb) = list(at.items())
        if len(ma) != 1 or len(mb) != 1 or ma == mb: continue
        dd = float(np.hypot(pa[0] - pb[0], pa[1] - pb[1]))
        if not (rim_dist[0] <= dd < rim_dist[1]): continue
        both_pads = kinds_at[pa] == {ck[1]} and kinds_at[pb] == {ck[1]}
        if area > (pad_sliver_area if both_pads else sliver_area):
            # a larger halo: the bright crescent wrapped around a contact frame, or the lens between two
            # frames, is still thin (a real diffusion strip of a crossunder is >= 5.5 px from its edge
            # inside; halos 2.9..4.1 px; checked on 60 pieces of 100..700 px)
            if area > halo_area or piece_thickness(work, tiles, [key[n] for n in members], _subc) > halo_thick: continue
        for i in links: rem[i] = True
        n_rim += 1
        D["problems"].append(f"info: contact-rim sliver cut: {k0} between contacts {pa} and {pb}")
    print(f"contact-rim slivers cut (before the conditional links): {n_rim}")
    n_rim += cut_gap_slivers(D, work, tiles, groups, inc, find, ar, w)
    return n_rim


def piece_bboxes(work, tiles, layer="D"):
    """global bbox of every sub-piece of one layer: {(tile, L, label): (x0, y0, x1, y1)} (inclusive)"""
    from scipy import ndimage as ndi
    bb = {}
    for t in tiles:
        z = np.load(os.path.join(work, "tiles", t["id"], "sub.npz"))
        for lb, sl in enumerate(ndi.find_objects(z["sreg" if layer == "D" else "smreg"]), 1):
            if sl is not None:
                bb[(t["id"], layer, lb)] = (sl[1].start + t["ox"], sl[0].start + t["oy"], sl[1].stop - 1 + t["ox"], sl[0].stop - 1 + t["oy"])
    return bb


def cut_gap_slivers(D, work, tiles, groups, inc, find, ar, w, max_area=600, max_thin=8, tol=2):
    """The gap between two rows of contact frames (or two diffusions facing each other across a 5 px field
    gap) read as a thin diffusion piece, reached by the contact windows of BOTH rows: it joined the two rows'
    metal lines (the precharge line y 1062 with the ground line y 1040 at (8721,1051); a pad signal strap
    with the ground plate at (8642,4737); eight more 100-130 px lenses just above the rim-sliver limit).
    Cut when the piece (stitch groups merged) has no terminals, is at most max_thin px across and max_area
    px, is linked only by contacts / pads, has contact places on BOTH long sides and none beyond its ends
    (a real crossunder strip has its contacts at its two ends), and every contact place on it also reaches
    another diffusion piece through the same metal: each contact keeps its own link."""
    E = D["E"]; key = D["key"]; rem = D["removed"]
    ck = (KINDS.index("contact"), KINDS.index("pad"))
    bbs = piece_bboxes(work, tiles, "D")
    place_d = defaultdict(set)
    for i in range(len(E)):
        if rem[i] or int(E[i, 2]) not in ck: continue
        u, v = int(E[i, 0]), int(E[i, 1])
        for a, b in ((u, v), (v, u)):
            ka, kb = key[a], key[b]
            if isinstance(ka, tuple) and len(ka) == 3 and ka[1] == "D" and isinstance(kb, tuple) and len(kb) == 3 and kb[1] == "M":
                place_d[(round(float(E[i, 3])), round(float(E[i, 4])), find(b))].add(find(a))
    n_gap = 0
    for g_, members in groups.items():
        k0 = key[members[0]]
        if k0[1] != "D": continue
        if any(w[n] != [0, 0, 0] for n in members): continue
        area = max(ar.get(key[n], 10 ** 9) for n in members)
        if area > max_area: continue
        links = [i for n in members for i in inc[n] if not rem[i]]
        if not links or any(int(E[i, 2]) not in ck for i in links): continue
        bl = [bbs[key[n]] for n in members if key[n] in bbs]
        if not bl: continue
        x0, y0 = min(b[0] for b in bl), min(b[1] for b in bl); x1, y1 = max(b[2] for b in bl), max(b[3] for b in bl)
        horiz = (x1 - x0) >= (y1 - y0)
        if min(x1 - x0, y1 - y0) + 1 > max_thin: continue
        metals = set(); sides = set(); ok = True
        for i in links:
            u, v = int(E[i, 0]), int(E[i, 1]); o = v if find(u) == g_ else u
            mg = find(o); metals.add(mg)
            cx, cy = float(E[i, 3]), float(E[i, 4])
            along, across = (cx, cy) if horiz else (cy, cx)
            lo, hi, a0, a1 = (x0, x1, y0, y1) if horiz else (y0, y1, x0, x1)
            if not (lo - tol <= along <= hi + tol): ok = False; break        # beyond an end: a crossunder
            sides.add(-1 if across < a0 else (1 if across > a1 else 0))
            if not any(d != g_ for d in place_d[(round(cx), round(cy), mg)]): ok = False; break
        if not ok or len(metals) < 2 or not {-1, 1} <= sides: continue
        for i in links: rem[i] = True
        n_gap += 1
        D["problems"].append(f"info: contact-gap sliver cut: {k0} bbox ({x0},{y0})-({x1},{y1}) area {area}, "
                             f"{len(links)} contact links, {len(metals)} metals")
    print(f"contact-gap slivers cut: {n_gap}")
    return n_gap


def repair_shorts(D, work, tiles, rounds=3, sliver_area=100, rim_dist=(20, 30)):
    """A transistor whose source and drain are one net is (nearly always) an extraction error:
    some false link joins the two sides (likewise a gate on its own source / drain). On a path
    between the two, the links that are bridges of the net's graph each separate them. Cut such
    a bridge only when it is clearly weak: a contact to a small diffusion sliver that carries no
    transistor terminal and joins two different metal pieces through two different contacts
    (the bright rim between two stacked contact frames reads as diffusion). A sample showed
    that bridges in general (ghost unions, contacts to stripe fragments) are mostly real, so
    nothing else is cut. Manual joins, template and ROM links are never cut."""
    import networkx as nx
    ar = piece_areas(work, tiles)
    w = terminal_weights(D)
    E = D["E"]; key = D["key"]
    inc = defaultdict(list)
    for i in range(len(E)):
        if not D["removed"][i]:
            inc[int(E[i, 0])].append(i); inc[int(E[i, 1])].append(i)

    def sliver(n):
        """a small diffusion piece with exactly two links, both contacts at different places to
        different metal pieces, and no transistor terminal: the rim between two stacked frames"""
        kk = key[n]
        if not (isinstance(kk, tuple) and len(kk) == 3 and kk[1] == "D"): return False
        if ar.get(kk, 10 ** 9) > sliver_area or w[n] != [0, 0, 0] or len(inc[n]) != 2: return False
        a, b = inc[n]
        if KINDS[int(E[a, 2])] not in ("contact", "pad") or KINDS[int(E[b, 2])] not in ("contact", "pad"): return False
        ma = int(E[a, 0]) if int(E[a, 1]) == n else int(E[a, 1])
        mb = int(E[b, 0]) if int(E[b, 1]) == n else int(E[b, 1])
        far = (E[a, 3] - E[b, 3]) ** 2 + (E[a, 4] - E[b, 4]) ** 2 >= 10 ** 2
        return ma != mb and far

    # Pass 0: a sliver between two NEIGHBOURING contacts (centres 20-29 px apart) is the bright
    # halo between their dark frames over the field: 27 of 27 sampled were that, each one a
    # false short between two metal pieces. Cut it everywhere. Contacts >= 30 px apart on a
    # small piece are real diffusion jumpers under a metal line (7 of 8 sampled), and pieces
    # under 20 px join a contact to an adjacent small opening: both stay.
    n_rim = 0
    for n in range(len(key)):
        if not sliver(n): continue
        a, b = inc[n]
        dd = float(np.hypot(E[a, 3] - E[b, 3], E[a, 4] - E[b, 4]))
        if not (rim_dist[0] <= dd < rim_dist[1]): continue
        for i in (a, b):
            D["removed"][i] = True
        n_rim += 1
        D["problems"].append(f"info: contact-rim sliver cut: {key[n]} between contacts "
                             f"({E[a, 3]:.0f},{E[a, 4]:.0f}) and ({E[b, 3]:.0f},{E[b, 4]:.0f})")
    if n_rim:
        inc = defaultdict(list)
        for i in range(len(E)):
            if not D["removed"][i]:
                inc[int(E[i, 0])].append(i); inc[int(E[i, 1])].append(i)
    print(f"contact-rim slivers cut: {n_rim}")

    def suspicion(i):
        """only clearly weak links are cut; metal-ghost unions are mostly real (they restore a
        stripe under a metal line) and are never cut here"""
        u, v, k = int(E[i, 0]), int(E[i, 1]), int(E[i, 2])
        if KINDS[k] in ("contact", "pad") and (sliver(u) or sliver(v)): return 3
        return 0

    def pairs(comp):
        """(node a, node b) that must not be one net: S-D of every transistor, and G-S / G-D"""
        out = []
        for t in D["TR"]:
            if str(t[7]).split(":")[0] in ("ROM", "RAM", "manual") or str(t[7]).endswith((":rescued", ":rescued_c")): continue
            for i, j in ((5, 6), (4, 5), (4, 6)):
                if t[i] >= 0 and t[j] >= 0 and t[i] != t[j] and comp[t[i]] == comp[t[j]]:
                    out.append((t[i], t[j], "SD" if i == 5 else "G"))
        return out
    fixed, left = 0, 0
    nkind = Counter()
    for rnd in range(rounds):
        comp = components(D)
        shorts = pairs(comp)
        if not shorts: break
        by_c = defaultdict(list)
        for a_, b_, k_ in shorts: by_c[int(comp[a_])].append((a_, b_, k_))
        cut_now = {}
        for c, ts in by_c.items():
            nodes = set(np.nonzero(comp == c)[0].tolist())
            H = nx_graph(D, nodes)
            br = {frozenset(e) for e in nx.bridges(H)}
            for a_, b_, k_ in ts:
                try:
                    path = nx.shortest_path(H, a_, b_)
                except nx.NetworkXNoPath:
                    continue
                best, bi = 0, None
                for a, b in zip(path, path[1:]):
                    if frozenset((a, b)) not in br: continue
                    for i in H[a][b]["edges"]:
                        s_ = suspicion(i)
                        if s_ > best: best, bi = s_, i
                if best >= 3 and bi not in cut_now: cut_now[bi] = k_
        if not cut_now: break
        for i, k_ in cut_now.items():
            D["removed"][i] = True; nkind[k_] += 1
            D["problems"].append(f"info: short repair ({k_}): cut {KINDS[int(E[i, 2])]} at ({E[i, 3]:.0f},{E[i, 4]:.0f}) "
                                 f"{key[int(E[i, 0])]} - {key[int(E[i, 1])]}")
        fixed += len(cut_now)
    left = Counter(k_ for _, _, k_ in pairs(components(D)))
    D["problems"].append(f"info: short repair: {fixed} weak links cut {dict(nkind)}, left: {dict(left)} "
                         f"(SD: source == drain, G: gate on its own source/drain)")
    print(f"short repair: {fixed} weak links cut {dict(nkind)}, left {dict(left)}")


def add_crumb_links(D, work, tiles, maxa=60, gap=3, ratio=3):
    """Source / drain crumbs.  A gate window's dark ring can cut the strip next to it, and the crumb left inside the
    ring takes the transistor's terminal: n (2912,3269.5) of the decoder's control row had its source on a 12 px
    crumb under the VSS strip; the array of wide gates at x 2750-3260, y 2830-3065 lost most of its sources / drains
    so (251 dangling terminals chip-wide in ram77).  A source / drain that is the only terminal of its net (no gate
    either) on a diffusion piece of at most `maxa` px, with a piece >= `ratio` times bigger at most `gap` px beyond
    the crumb's far edge (along the source / drain axis, away from the gate centre), gets a conditional "crumb" link
    to that piece (judged like the pads in accept_candidates).  Overrides "crumb_links": false = off."""
    comp = components(D)
    cnt = Counter(); gcnt = Counter()
    for t in D["TR"]:
        for k in (5, 6):
            if t[k] >= 0: cnt[int(comp[t[k]])] += 1
        if t[4] >= 0: gcnt[int(comp[t[4]])] += 1
    kid = {k: i for i, k in enumerate(D["key"])}
    by_t = {t["id"]: t for t in tiles}
    CR = KINDS.index("crumb"); new = []; cache = {}

    def tile_maps(tid):
        if tid not in cache:
            if len(cache) > 4: cache.clear()
            from scipy import ndimage as ndi
            L_ = load_sub(work, tid); s = L_["sreg"]
            cache[tid] = (s, L_["dsub"], ndi.find_objects(s), np.bincount(s.ravel()))
        return cache[tid]
    for t in D["TR"]:
        for k in (5, 6):
            n = t[k]
            if n < 0: continue
            c = int(comp[n])
            if cnt[c] != 1 or gcnt[c] != 0: continue
            kk = D["key"][n]
            if not (isinstance(kk, tuple) and len(kk) == 3 and kk[1] == "D"): continue
            tid, _, v = kk
            s, ds, objs, area = tile_maps(tid)
            if v > len(objs) or objs[v - 1] is None or area[v] > maxa: continue
            sl = objs[v - 1]; ys, xs = np.nonzero(s[sl] == v); ys = ys + sl[0].start; xs = xs + sl[1].start
            tl = by_t[tid]; dx, dy = xs.mean() - (t[0] - tl["ox"]), ys.mean() - (t[1] - tl["oy"])
            ux, uy = ((1 if dx > 0 else -1), 0) if abs(dx) >= abs(dy) else (0, (1 if dy > 0 else -1))
            hit = None
            for step in range(1, gap + 1):
                if ux:
                    xe = (xs.max() if ux > 0 else xs.min()) + ux * step
                    pts = [(xe, y) for y in range(ys.min(), ys.max() + 1)]
                else:
                    ye = (ys.max() if uy > 0 else ys.min()) + uy * step
                    pts = [(x, ye) for x in range(xs.min(), xs.max() + 1)]
                vals = [int(s[y, x]) for x, y in pts if 0 <= y < s.shape[0] and 0 <= x < s.shape[1]]
                vals = [q for q in vals if q > 0 and q != v and ds[q] >= 0]
                if vals:
                    w = Counter(vals).most_common(1)[0][0]
                    hit = (w, pts[len(pts) // 2]); break
            if hit is None or area[hit[0]] < ratio * area[v]: continue
            u = kid.get((tid, "D", hit[0]))
            if u is None: continue                       # a piece linked to nothing: no use
            new.append((n, u, CR, hit[1][0] + tl["ox"], hit[1][1] + tl["oy"]))
    if new:
        D["E"] = np.vstack([D["E"], np.array(new, np.float64)])
        D["removed"] = np.concatenate([D["removed"], np.zeros(len(new), bool)])
    D["problems"].append(f"info: {len(new)} dangling sources / drains on crumbs: conditional crumb links "
                         f"(crumb <= {maxa} px, piece >= {ratio}x within {gap} px)")
    print(f"crumb links: {len(new)} candidates")


def add_shadow_links(D, work, tiles, maxgap=6, minrun=3, maxdark=0.15, minpale=0.6, minmetal=0.7, typeshare=0.6):
    """Metal-trace gaps the extraction left open.  A metal line crossing a diffusion stripe leaves a pale trace on
    the no-metal photo; extract.py bridges the small ones, but a trace that runs into the stripe's edge or into a
    neighbour's outline stays a gap: the n+ source strips of the decoder's control-row keys (x 2950-6610, y ~3220-
    3260: 17 keys whose sources stop 4-6 px short of the VSS rail, among them the driver of decoder row r10).  Two
    diffusion sub-pieces of one tile facing each other across 1..maxgap px along >= minrun rows or columns, the gap
    pixels in no piece, <= maxdark of them dark (an oxide step ends a real stripe), >= minpale pale (field, bright
    core or grey classes; not n+ / p+, which is a cut or a channel), >= minmetal under metal (grown by 2 px: the
    photos are registered to 2-3 px), both pieces of one colour (n+ or p+ share >= typeshare; a piece too pale to
    tell takes the type of its transistors) and no transistor in the gap's box: a conditional "shadow" link, judged
    like the pads (accept_candidates).  The S==D rule keeps it off the long channels of the "chan" arrays (the n+
    band over the lower right PLA's input inverters, y ~5380-5408, is such an array, not a cut VSS strip).
    Overrides "shadow_links": false = off."""
    kid = {k: i for i, k in enumerate(D["key"])}
    SH = KINDS.index("shadow"); new = []
    TRxy = np.array([[t[0], t[1]] for t in D["TR"]], np.float64).reshape(-1, 2)
    term_ty = defaultdict(set)                          # piece node -> types of the transistors with S/D on it
    for t in D["TR"]:
        for k in (5, 6):
            if t[k] >= 0 and t[2] in ("n", "p"): term_ty[int(t[k])].add(t[2])
    pale_cls = np.array([False, True, False, True, False, True])
    for t in tiles:
        tid, ox, oy, c = t["id"], t["ox"], t["oy"], t["core"]
        L_ = load_sub(work, tid); s = L_["sreg"]; ds = L_["dsub"]; del L_
        import cv2
        sm = cv2.dilate((load_sub(work, tid)["smreg"] > 0).astype(np.uint8), np.ones((5, 5), np.uint8))  # photos registered to 2-3 px
        pc = np.load(os.path.join(work, "tiles", tid, "labels.npz"))["pc"]
        H, W = s.shape
        cx0, cy0, cx1, cy1 = c[0] - ox, c[1] - oy, c[2] - ox, c[3] - oy
        ok = np.zeros(int(s.max()) + 1, bool); m_ = ds[:len(ok)] >= 0; ok[:len(m_)] = m_; ok[0] = False
        lab_ = np.where(ok[s], s, 0)
        acc = {}

        def take(a, b, gx, gy):
            k = (a, b) if a < b else (b, a)
            r = acc.get(k)
            if r is None: r = acc[k] = [0, 0, 0, 0, 0, [], []]
            cl = pc[gy, gx]
            r[0] += 1; r[1] += len(cl); r[2] += int((cl == 0).sum()); r[3] += int(pale_cls[np.minimum(cl, 5)].sum())
            r[4] += int((sm[gy, gx] > 0).sum()); r[5].extend((gx + ox).tolist()); r[6].extend((gy + oy).tolist())
        for horiz in (True, False):
            rng = range(max(0, cy0), min(H, cy1)) if horiz else range(max(0, cx0), min(W, cx1))
            for q in rng:
                line = lab_[q] if horiz else lab_[:, q]
                xs = np.nonzero(line)[0]
                if len(xs) < 2: continue
                gap = xs[1:] - xs[:-1] - 1
                a = line[xs[:-1]]; b = line[xs[1:]]
                for i in np.nonzero((gap >= 1) & (gap <= maxgap) & (a != b))[0]:
                    g_ = np.arange(xs[i] + 1, xs[i + 1])
                    mid = g_.mean()
                    if horiz:
                        if not (cx0 <= mid < cx1): continue
                        take(int(a[i]), int(b[i]), g_, np.full(len(g_), q))
                    else:
                        if not (cy0 <= mid < cy1): continue
                        take(int(a[i]), int(b[i]), np.full(len(g_), q), g_)
        if not acc:
            continue
        nl_ = int(s.max()) + 1
        nn = np.bincount(s[pc == 2], minlength=nl_); pp = np.bincount(s[pc == 4], minlength=nl_)

        def ty(v):
            tot = nn[v] + pp[v]
            if tot >= 10:
                if nn[v] >= typeshare * tot: return "n"
                if pp[v] >= typeshare * tot: return "p"
                return "?"
            tt = term_ty.get(kid.get((tid, "D", v)), set())       # a piece too pale to tell: its terminals
            return next(iter(tt)) if len(tt) == 1 else None
        for (a, b), (cr, npx, ndk, npl, nmt, gxs, gys) in acc.items():
            if cr < minrun or ndk > maxdark * npx or npl < minpale * npx or nmt < minmetal * npx: continue
            ta_, tb_ = ty(a), ty(b)
            if "?" in (ta_, tb_) or (ta_ is None and tb_ is None) or (ta_ and tb_ and ta_ != tb_): continue
            x0, x1, y0, y1 = min(gxs) - 3, max(gxs) + 3, min(gys) - 3, max(gys) + 3
            if len(TRxy) and ((TRxy[:, 0] >= x0) & (TRxy[:, 0] <= x1) & (TRxy[:, 1] >= y0) & (TRxy[:, 1] <= y1)).any():
                continue
            u, v = kid.get((tid, "D", a)), kid.get((tid, "D", b))
            if u is None or v is None: continue
            new.append((u, v, SH, float(np.median(gxs)), float(np.median(gys))))
        del s, ds, sm, pc, lab_
    if new:
        D["E"] = np.vstack([D["E"], np.array(new, np.float64)])
        D["removed"] = np.concatenate([D["removed"], np.zeros(len(new), bool)])
    D["problems"].append(f"info: {len(new)} pale metal-trace gaps between diffusion pieces of one colour: conditional "
                         f"shadow links (gap <= {maxgap} px over >= {minrun} rows / columns)")
    print(f"shadow links: {len(new)} candidates")


def accept_candidates(D):
    """Conditional links, accepted one by one with a union-find over the nets built without them.
    * "pad": contacts on dark-cut pads (extract.py, pad_contacts; 1110 chip-wide). A few are no
      contacts: a grey square between two gates under their gate line, a pad of the VSS line on a
      stripe of VDD. Rejected when the union would join two differently named nets, put a gate on its
      own source/drain, put a transistor's source and drain on one net, or give VDD a net with more
      n than p sources/drains (VSS: more p than n).
    * "cap": one-side line bridges; rejected on the same grounds and also when both nets already
      carry sources/drains (or a name): drawn unconditionally, some joined two driven nets.
    * "bigwin": big contact openings the extraction skipped (contact bars, see build); judged like the pads and
      rejected unless one side is a named VDD / VSS net.
    * "crumb": a dangling source / drain on a crumb - the piece beyond it (add_crumb_links); judged like the pads.
    * "shadow": two pieces of one colour across a pale metal trace (add_shadow_links); judged like the pads, every
      accepted one logged.
    Pads go first, then the big openings: they are physical contacts, and the bridges are judged against the nets
    they make.
    Overrides "cap_trust_boxes" [[x0, y0, x1, y1(, note)]]: inside, "cap" links are not rejected for joining two
    driven nets (the decoder rows: gate-window rings on continuous metal lines driven from both ends)."""
    E = D["E"]; rem = D["removed"]
    trust = [tuple(b[:4]) for b in D.get("cap_trust", [])]

    def cap_trusted(x, y):
        return any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in trust)
    kinds = [KINDS.index("pad"), KINDS.index("bigwin"), KINDS.index("crumb"), KINDS.index("shadow"), KINDS.index("cap")]
    cand = {k: [i for i in np.nonzero(E[:, 2] == k)[0].tolist() if not rem[i]] for k in kinds}
    if not any(cand.values()): return
    for k in kinds:
        for i in cand[k]: rem[i] = True
    comp = components(D)
    drv = defaultdict(bool); gate_of = defaultdict(set); s_of = defaultdict(set); d_of = defaultdict(set)
    names = defaultdict(set); nsd = Counter(); psd = Counter()
    for ti, t in enumerate(D["TR"]):
        if str(t[7]).endswith((":rescued", ":rescued_c")): continue      # judged without the rescued gates
        if t[4] >= 0: gate_of[int(comp[t[4]])].add(ti)
        if t[5] >= 0: drv[int(comp[t[5]])] = True; s_of[int(comp[t[5]])].add(ti)
        if t[6] >= 0: drv[int(comp[t[6]])] = True; d_of[int(comp[t[6]])].add(ti)
        for k in (5, 6):
            if t[k] >= 0:
                if t[2] == "n": nsd[int(comp[t[k]])] += 1
                elif t[2] == "p": psd[int(comp[t[k]])] += 1

    def wrong_rail(r, x):
        """x joining the rail net r: VDD takes p-dominated nets only, VSS n-dominated ones (two n
        transistors' middle node put on VDD through a chain of pads; such a node has no p terminal)"""
        if "VDD" in names[r] and not names[x]: return nsd[x] > psd[x]
        if "VSS" in names[r] and not names[x]: return psd[x] > nsd[x]
        return False
    for node, nm in D["names"]:
        drv[int(comp[node])] = True; names[int(comp[node])].add(nm)
    par = {}

    def find(x):
        r = x
        while par.get(r, r) != r: r = par[r]
        while par.get(x, x) != r: par[x], x = r, par[x]
        return r
    for k in kinds:
        kn = KINDS[k]; acc = Counter()
        for i in cand[k]:
            a, b = find(int(comp[int(E[i, 0])])), find(int(comp[int(E[i, 1])]))
            if a == b:
                rem[i] = False; acc["same"] += 1; continue
            why = None
            if kn == "cap" and drv[a] and drv[b] and not cap_trusted(E[i, 3], E[i, 4]): why = "two driven"
            elif kn == "bigwin" and not ({"VDD", "VSS"} & (names[a] | names[b])): why = "not a rail"
            elif names[a] and names[b] and names[a] != names[b]: why = "rail to rail"
            elif (gate_of[a] & (s_of[b] | d_of[b])) or (gate_of[b] & (s_of[a] | d_of[a])): why = "gate on own S/D"
            elif (s_of[a] & d_of[b]) or (s_of[b] & d_of[a]): why = "S==D"
            elif wrong_rail(a, b) or wrong_rail(b, a): why = "wrong rail type"
            if why:
                acc[why] += 1
                D["problems"].append(f"info: {kn} link rejected ({why}) at ({E[i, 3]:.0f},{E[i, 4]:.0f})")
                continue
            if len(gate_of[a]) + len(s_of[a]) + len(d_of[a]) > len(gate_of[b]) + len(s_of[b]) + len(d_of[b]): a, b = b, a
            par[a] = b; drv[b] = drv[a] or drv[b]
            gate_of[b] |= gate_of.pop(a, set()); s_of[b] |= s_of.pop(a, set()); d_of[b] |= d_of.pop(a, set())
            names[b] |= names.pop(a, set()); nsd[b] += nsd.pop(a, 0); psd[b] += psd.pop(a, 0)
            rem[i] = False; acc["accepted"] += 1
            if kn == "shadow": D["problems"].append(f"info: shadow link accepted at ({E[i, 3]:.0f},{E[i, 4]:.0f})")
        D["problems"].append(f"info: conditional links ({kn}): {dict(acc)}")
        print(f"{kn} links: {dict(acc)}")


def fix_orientation(D):
    """A gate window with diffusion on all four sides has two possible source/drain pairs;
    the extractor picked one locally. Take the other one when it leaves fewer sides dangling
    (a side dangles when no other transistor terminal is on its net)."""
    comp = components(D)
    cnt = Counter()
    for t in D["TR"]:
        for k in (4, 5, 6):
            if t[k] >= 0: cnt[int(comp[t[k]])] += 1
    nsw = 0
    for t in D["TR"]:
        if len(t) < 10 or t[8] < 0 or t[9] < 0: continue
        mine = Counter(int(comp[t[k]]) for k in (4, 5, 6) if t[k] >= 0)

        def dang(a, b):
            return sum(1 for x in (a, b) if x < 0 or cnt[int(comp[x])] - mine[int(comp[x])] <= 0)
        if dang(t[8], t[9]) < dang(t[5], t[6]):
            for k in (5, 6):
                if t[k] >= 0: cnt[int(comp[t[k]])] -= 1
            t[5], t[6], t[8], t[9] = t[8], t[9], t[5], t[6]
            for k in (5, 6):
                if t[k] >= 0: cnt[int(comp[t[k]])] += 1
            t[3] = "h" if t[3] == "v" else "v"
            nsw += 1
    return nsw


def components(D):
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    n = len(D["key"]); E = D["E"][~D["removed"]]
    u, v = E[:, 0].astype(np.int64), E[:, 1].astype(np.int64)
    A = coo_matrix((np.ones(len(u)), (u, v)), shape=(n, n))
    return connected_components(A, directed=False)[1]


def window_sizes(work):
    """size(x, y) -> [width in x, width in y, area] of the closed bright window there (strips.npy, strips_hi.npy)"""
    M = []
    for f in ("strips", "strips_hi"):
        if os.path.exists(os.path.join(work, f + ".npy")):
            M.append((np.load(os.path.join(work, f + ".npy"), mmap_mode="r"), np.load(os.path.join(work, f + "_info.npz"))["st"]))

    def size(x, y):
        xi, yi = int(round(x)), int(round(y))
        for S, st in M:
            v = np.asarray(S[max(0, yi - 1):yi + 2, max(0, xi - 1):xi + 2]).ravel(); v = v[v > 0]
            if not len(v): continue
            a, b, w, h, n = (int(q) for q in st[int(np.bincount(v).argmax())])
            if n < 6000 and min(w, h) <= 40: return [w, h, n]
        return None
    return size


def write_netlist(work, D):
    comp = components(D)
    TR = D["TR"]; gid = {}

    def G(node):
        if node < 0: return None
        c = int(comp[node])
        if c not in gid: gid[c] = len(gid)
        return gid[c]
    names = {}
    for node, nm in D["names"]:
        names.setdefault(G(node), nm)
    # every net of a rail (the extraction leaves VSS in 5 pieces, VDD in 6; only one per name was judged before)
    rails = {"VDD": set(), "VSS": set()}
    for k, v in names.items():
        if v in rails: rails[v].add(k)
    T = []; n_tiny_drop = 0
    for t in TR:
        g_, s_, d_ = G(t[4]), G(t[5]), G(t[6])
        # a tiny gate opening (extract.py tiny_win) is a guess from a speck of light: drop it when its
        # terminals say it is none (gate on its own source / drain, source == drain, p on VSS, n on VDD)
        r_ = rails["VSS" if t[2] == "p" else "VDD"]
        if str(t[7]).endswith(":rescued_c") and (s_ == d_ or s_ in r_ or d_ in r_):
            D["problems"].append(f"info: guessed gate dropped ({t[0]},{t[1]}) {t[2]} {t[7]} g/s/d {g_}/{s_}/{d_}")
            n_tiny_drop += 1; continue
        if str(t[7]).endswith((":tiny", ":shift", ":rescued")) and ((g_ is not None and g_ in (s_, d_)) or s_ == d_ or
                                                                    s_ in r_ or d_ in r_):
            D["problems"].append(f"info: guessed gate dropped ({t[0]},{t[1]}) {t[2]} {t[7]} g/s/d {g_}/{s_}/{d_}")
            n_tiny_drop += 1; continue
        T.append(dict(id=len(T), x=t[0], y=t[1], type=t[2], orient=t[3], g=g_, s=s_, d=d_, tile=t[7]))
    if n_tiny_drop: print("guessed gates (tiny / shifted probes / rescued) dropped (gate on own S/D, S==D, wrong rail):", n_tiny_drop)
    nets = {str(i): dict(name=names.get(i), port=False) for i in gid.values()}
    CP = [dict(x=c_[0], y=c_[1], type=c_[2], g=G(c_[3]), to=G(c_[4])) for c_ in D.get("caps", [])]
    size_ = window_sizes(work)               # "win": [width in x, width in y, area] of the thin-oxide window, px (None = not found)
    for q_ in T + CP: q_["win"] = size_(q_["x"], q_["y"])
    nets = {str(i): dict(name=names.get(i), port=False) for i in gid.values()}
    out = dict(transistors=T, caps=CP, contacts=[], nets=nets, problems=D["problems"],
               stats=dict(transistors=len(T), n=sum(x["type"] == "n" for x in T), p=sum(x["type"] == "p" for x in T),
                          q=sum(x["type"] == "?" for x in T), nets=len(nets), edges=int(len(D["E"])),
                          cut=int(D["removed"].sum())))
    json.dump(out, open(os.path.join(work, "chip_netlist.json"), "w"), indent=0)
    # node -> global net, for the debugging commands
    np.save(os.path.join(work, "egraph_comp.npy"), comp)
    json.dump({str(k): v for k, v in gid.items()}, open(os.path.join(work, "egraph_gid.json"), "w"))
    print(json.dumps(out["stats"]), "problems", len(D["problems"]))
    return out


def terminal_weights(D):
    """per node: number of n / p source-drain terminals and gates attached"""
    w = defaultdict(lambda: [0, 0, 0])
    for t in D["TR"]:
        if str(t[7]).endswith((":rescued", ":rescued_c")): continue     # rescued gates: no evidence for the link repairs
        if t[4] >= 0: w[t[4]][2] += 1
        for k in (5, 6):
            if t[k] >= 0: w[t[k]][0 if t[2] == "n" else 1] += 1
    return w


def node_xy(D, work):
    """a representative global position per node (mean of its edges / terminals)"""
    acc = defaultdict(lambda: [0.0, 0.0, 0])
    for u, v, k, x, y in D["E"]:
        for n in (int(u), int(v)):
            a = acc[n]; a[0] += x; a[1] += y; a[2] += 1
    for t in D["TR"]:
        for n in t[4:7]:
            if n >= 0:
                a = acc[n]; a[0] += t[0]; a[1] += t[1]; a[2] += 1
    return {n: (a[0] / a[2], a[1] / a[2]) for n, a in acc.items()}


def load(work):
    return pickle.load(open(os.path.join(work, "egraph.pkl"), "rb"))


def nx_graph(D, nodes):
    import networkx as nx
    H = nx.Graph()
    H.add_nodes_from(nodes)
    for i, (u, v, k, x, y) in enumerate(D["E"]):
        if D["removed"][i]: continue
        u, v = int(u), int(v)
        if u in nodes and v in nodes and u != v:
            if H.has_edge(u, v):
                H[u][v]["capacity"] += 1; H[u][v]["edges"].append(i)
            else:
                H.add_edge(u, v, capacity=1, edges=[i])
    return H


def find_node(D, work, layer, x, y):
    tiles = tiles_of(work)
    for t in tiles:
        c = t["core"]
        if c[0] <= x < c[2] and c[1] <= y < c[3]:
            z = np.load(os.path.join(work, "tiles", t["id"], "sub.npz"))
            arr = z["smreg"] if layer == "M" else z["sreg"]
            lx, ly = int(round(x - t["ox"])), int(round(y - t["oy"]))
            v = arr[max(0, ly - 1):ly + 2, max(0, lx - 1):lx + 2].ravel(); v = v[v > 0]
            if not len(v): return None
            k = (t["id"], layer, int(np.bincount(v).argmax()))
            return D["key"].index(k) if k in set(D["key"]) else None
    return None


if __name__ == "__main__":
    work, cmd = sys.argv[1], sys.argv[2]
    if cmd == "build" or (len(sys.argv) > 3 and sys.argv[3] == "build"):
        ov = sys.argv[2]
        D = build(work, ov)
        write_netlist(work, D)
    elif cmd == "netat":            # netat L x y [L x y ...]: global net under points
        D = load(work); comp = np.load(os.path.join(work, "egraph_comp.npy"))
        gid = {int(k): v for k, v in json.load(open(os.path.join(work, "egraph_gid.json"))).items()}
        a = sys.argv[3:]
        for i in range(0, len(a), 3):
            nd = find_node(D, work, a[i], float(a[i + 1]), float(a[i + 2]))
            print(a[i], a[i + 1], a[i + 2], "->", None if nd is None else (D["key"][nd], gid.get(int(comp[nd]))))
    elif cmd == "big":
        N = int(sys.argv[3]) if len(sys.argv) > 3 else 12
        nl = json.load(open(os.path.join(work, "chip_netlist.json")))
        st = defaultdict(lambda: {"n": 0, "p": 0, "g": 0, "?": 0, "xs": [], "ys": []})
        for t in nl["transistors"]:
            for k in ("s", "d", "g"):
                n = t[k]
                if n is None: continue
                e = st[n]
                if k == "g": e["g"] += 1
                else: e[t["type"]] += 1
                e["xs"].append(t["x"]); e["ys"].append(t["y"])
        for n in sorted(st, key=lambda n: -(st[n]["n"] + st[n]["p"] + st[n]["g"]))[:N]:
            e = st[n]
            print(f"net {n:5d} {str(nl['nets'][str(n)].get('name') or ''):4s} n {e['n']:4d} p {e['p']:4d} g {e['g']:4d}"
                  f"  x {min(e['xs']):.0f}-{max(e['xs']):.0f} y {min(e['ys']):.0f}-{max(e['ys']):.0f}")
    elif cmd == "rails":
        N = int(sys.argv[3]) if len(sys.argv) > 3 else 10
        D = load(work); comp = np.load(os.path.join(work, "egraph_comp.npy"))
        gid = {int(k): v for k, v in json.load(open(os.path.join(work, "egraph_gid.json"))).items()}
        w = terminal_weights(D); xy = node_xy(D, work)
        # sum over the node and its direct neighbours (a metal bus + the diffusion it contacts)
        nb = defaultdict(set)
        for i, (u, v, k, x, y) in enumerate(D["E"]):
            if not D["removed"][i]: nb[int(u)].add(int(v)); nb[int(v)].add(int(u))
        sc = {n: [sum(w[m][j] for m in nb[n] | {n}) for j in range(3)] for n in set(w) | set(nb)}
        for j, nm_ in ((0, "n S/D"), (1, "p S/D")):
            print(f"-- most {nm_} around one piece:")
            for n in sorted(sc, key=lambda n: -sc[n][j])[:N]:
                x, y = xy.get(n, (0, 0))
                print(f"  {D['key'][n]} at ({x:.0f},{y:.0f}) n {sc[n][0]} p {sc[n][1]} g {sc[n][2]}  net {gid.get(int(comp[n]))}")
    elif cmd == "cut":
        import networkx as nx
        a = sys.argv[3:]
        D = load(work); comp = np.load(os.path.join(work, "egraph_comp.npy"))
        kidx = {k: i for i, k in enumerate(D["key"])}

        def endpoint(a):      # "tile:L:label", "RAM:<template net>" or L x y
            if a[0].startswith("RAM:"):
                return kidx.get(("RAM", a[0][4:])), a[1:]
            if ":" in a[0]:
                tid, L_, lb = a[0].split(":"); return kidx.get((tid, L_, int(lb))), a[1:]
            return find_node(D, work, a[0], float(a[1]), float(a[2])), a[3:]
        s, a = endpoint(a); t, a = endpoint(a)
        if s is None or t is None: sys.exit(f"no piece at a point: {s} {t}")
        if comp[s] != comp[t]: sys.exit("the two points are already on different nets")
        nodes = set(np.nonzero(comp == comp[s])[0].tolist())
        H = nx_graph(D, nodes)
        cut = nx.minimum_edge_cut(H, s, t)
        w = terminal_weights(D)
        print(f"component: {len(nodes)} pieces; minimum cut {len(cut)} edge groups")
        H2 = H.copy(); H2.remove_edges_from(cut)
        side = nx.node_connected_component(H2, s)
        for u, v in sorted(cut, key=lambda e: D["E"][H[e[0]][e[1]]["edges"][0]][4]):
            for i in H[u][v]["edges"]:
                e = D["E"][i]
                print(f"  {KINDS[int(e[2])]:8s} ({e[3]:.0f},{e[4]:.0f})  {D['key'][u]} - {D['key'][v]}")
        ws = [sum(w[n][j] for n in side) for j in range(3)]; wt = [sum(w[n][j] for n in nodes) for j in range(3)]
        print(f"side of the first point: n {ws[0]} p {ws[1]} g {ws[2]};  other side: n {wt[0]-ws[0]} p {wt[1]-ws[1]} g {wt[2]-ws[2]}")
    elif cmd == "split":
        # split NET k: minimum cut between all pieces carrying >= k p sources/drains (and no n)
        # and all pieces carrying >= k n (and no p): where a VDD-like and a VSS-like part touch
        import networkx as nx
        net = int(sys.argv[3]); kmin = int(sys.argv[4]) if len(sys.argv) > 4 else 3
        D = load(work); comp = np.load(os.path.join(work, "egraph_comp.npy"))
        gid = {int(k): v for k, v in json.load(open(os.path.join(work, "egraph_gid.json"))).items()}
        cid = next(c for c, n in gid.items() if n == net)
        nodes = set(np.nonzero(comp == cid)[0].tolist())
        H = nx_graph(D, nodes); w = terminal_weights(D); xy = node_xy(D, work)
        P_ = [n for n in nodes if w[n][1] >= kmin and w[n][0] == 0]
        N_ = [n for n in nodes if w[n][0] >= kmin and w[n][1] == 0]
        if not P_ or not N_:
            # around one piece: the piece plus its direct neighbours (a bus and its contacts)
            nb_ = defaultdict(set)
            for u_, v_ in H.edges(): nb_[u_].add(v_); nb_[v_].add(u_)
            sc_ = {n: [sum(w[m][j] for m in nb_[n] | {n}) for j in range(2)] for n in nodes}
            if not P_: P_ = [n for n in nodes if sc_[n][1] >= kmin and sc_[n][0] == 0]
            if not N_: N_ = [n for n in nodes if sc_[n][0] >= kmin and sc_[n][1] == 0]
        if not P_ or not N_: sys.exit(f"net {net}: no p-only or no n-only pieces with >= {kmin} terminals")
        for n in P_: H.add_edge("SRC", n, capacity=10 ** 9)
        for n in N_: H.add_edge(n, "SNK", capacity=10 ** 9)
        val, (S_, T_) = nx.minimum_cut(H, "SRC", "SNK")
        print(f"net {net}: {len(nodes)} pieces; {len(P_)} p-pieces, {len(N_)} n-pieces; cut {val}")
        cut = [(u, v) for u in S_ for v in H[u] if v in T_ and u != "SRC" and v != "SNK"]
        for u, v in sorted(cut, key=lambda e: D["E"][H[e[0]][e[1]]["edges"][0]][3]):
            for i in H[u][v]["edges"]:
                e = D["E"][i]
                print(f"  {KINDS[int(e[2])]:8s} ({e[3]:.0f},{e[4]:.0f})  {D['key'][u]} - {D['key'][v]}")
        ws = [sum(w[n][j] for n in S_ if n != "SRC") for j in range(3)]
        wt = [sum(w[n][j] for n in T_ if n != "SNK") for j in range(3)]
        print(f"p side: n {ws[0]} p {ws[1]} g {ws[2]};  n side: n {wt[0]} p {wt[1]} g {wt[2]}")
    elif cmd == "bridges":
        import networkx as nx
        net = int(sys.argv[3]); N = int(sys.argv[4]) if len(sys.argv) > 4 else 15
        D = load(work); comp = np.load(os.path.join(work, "egraph_comp.npy"))
        gid = {int(k): v for k, v in json.load(open(os.path.join(work, "egraph_gid.json"))).items()}
        cid = next(c for c, i in gid.items() if i == net)
        nodes = set(np.nonzero(comp == cid)[0].tolist())
        H = nx_graph(D, nodes); w = terminal_weights(D)
        tot = sum(sum(w[n]) for n in nodes)
        br = [(u, v) for u, v in nx.bridges(H) if H[u][v]["capacity"] == 1]
        H2 = H.copy(); H2.remove_edges_from(br)
        blk = {}
        for bi, cc in enumerate(nx.connected_components(H2)):
            for n in cc: blk[n] = bi
        bw = Counter()
        for n in nodes: bw[blk[n]] += sum(w[n])
        tree = defaultdict(list)
        for u, v in br: tree[blk[u]].append((blk[v], (u, v))); tree[blk[v]].append((blk[u], (u, v)))
        root = blk[next(iter(nodes))]; order, par, seen = [], {root: None}, {root}
        stack = [root]
        while stack:
            b = stack.pop(); order.append(b)
            for c_, e in tree[b]:
                if c_ not in seen: seen.add(c_); par[c_] = (b, e); stack.append(c_)
        sub = Counter(bw)
        for b in reversed(order):
            if par[b]: sub[par[b][0]] += sub[b]
        res = []
        for b in order:
            if par[b]:
                s1 = sub[b]; u, v = par[b][1]
                res.append((min(s1, tot - s1), u, v, s1))
        res.sort(reverse=True)
        print(f"net {net}: {len(nodes)} pieces, {tot} terminals, {len(br)} bridges")
        for m_, u, v, s1 in res[:N]:
            e = D["E"][H[u][v]["edges"][0]]
            print(f"  {KINDS[int(e[2])]:8s} ({e[3]:.0f},{e[4]:.0f}) splits {s1} / {tot - s1}   {D['key'][u]} - {D['key'][v]}")
