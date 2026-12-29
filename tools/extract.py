"""Transistor-level netlist extraction from an aligned (no-metal, metal) crop pair.

Model of the process (CMOS, aluminium gate, single metal):
  * no-metal photo: dark outlines (oxide steps) split the picture into regions:
    pink field oxide, p+ diffusion (cyan), n+ diffusion (olive), and small bright
    "cores" = openings: contact cuts (bigger, pale green) and thin-oxide gate
    windows (small, neutral).
  * metal photo: pale-yellow aluminium.
  * contact  -> joins the metal above it with the diffusion around it
  * gate     -> transistor: G = metal above, S/D = diffusion on two opposite sides

Usage: python -I extract.py <dir with nm.png, m.png> [overrides.json]
Writes netlist.json, report.txt and overlay images into the same dir.
overrides.json (optional, manual corrections):
  {"drop_windows": [[x, y], ...], "add_windows": [{"x":..,"y":..,"type":"contact|gate"}],
   "retype_windows": [{"x":..,"y":..,"type":"contact|gate"}], "params": {...},
   "metal_links"/"metal_cuts": [[x1,y1,x2,y2]], "joins": [["D"|"M",x1,y1,"D"|"M",x2,y2]],
   "names": {"VDD": [["D",x,y], ...], ...},
   "fix_gates": [{"x":..,"y":..,"s":["D",x,y],"d":["D",x,y],"orient":"h|v"}]}
"""
import sys, os, json
from collections import defaultdict, Counter
import numpy as np
import cv2
from scipy import ndimage as ndi
from skimage import morphology

d = sys.argv[1]
OV = json.load(open(sys.argv[2], encoding="utf-8")) if len(sys.argv) > 2 else {}
P = dict(dark_L=100, field_a=136, n_b=124, p_b_max=118, core_L=143, core_a_max=127.5,
         ring_dark_frac=0.5, contact_area=45, metal_L=170, metal_shallow_L=140, probe_max=12, contact_reach=10, contact_rim=3, bridge_span=26, well_min=100, min_sd_area=12, other_a_max=127, ghost_a_max=134, p_a_max=128, contact_min_reg=25, core_diff_a_max=200, other_diff_a_max=127, field_comp_a=126, field_pix_a=122, field_min_halfw=5, contact_min_thick=7, gate_max_thick=4, bar_aspect=2.2, bar_max_thick=8, win_chroma_max=18, step_add=5, step_dil=7, bar_max_len=50, bar_cap=3, ghost_gap=13, ghost_metal_frac=0.7, ghost_ring_frac=0.6, win_metal_L=150, ray_skip_box=1, ray_frame_max=5, bar_sd_gap=9, bar_sd_depth=0, eared_sd_max=5, eared_min_area=30, bar_contact_min_area=30, bar_sd_reach=7, bar_cap_one_side=1, bar_cap_cand=1, cand_min_part=20, pad_contacts=1, pad_min_area=30, pad_max_area=200, pad_aspect=1.6, pad_fill=0.55, pad_ring=0.95, pad_metal_L=150, owire=1, ow_min_area=60, ow_max_area=30000, ow_min_hw=2.0, ow_max_hw=6.5, ow_min_len=30, ow_aspect=4, ow_unl=0.5, ow_out_diff=0.2, bar_cp_sides=1, tiny_win=0, tiny_one_pair=0, tiny_L=138, tiny_ring=0.75, probe_shift=0, probe_contact=0, type_by="well", overlays=True)
P.update(OV.get("params", {}))

nm = cv2.imread(os.path.join(d, "nm.png"))
mt = cv2.imread(os.path.join(d, "m.png"))
Hh, Ww = nm.shape[:2]
lab = cv2.cvtColor(cv2.GaussianBlur(nm, (3, 3), 0.8), cv2.COLOR_BGR2LAB).astype(np.float32)
L, A, B = lab[..., 0], lab[..., 1], lab[..., 2]

# ---------------------------------------------------------------- pixel classes
# 0 dark outline, 1 field oxide, 2 n+ (olive), 3 bright core, 4 p+ (cyan), 5 other
dark = L < P["dark_L"]
pc = np.full(L.shape, 5, np.uint8)
pc[(B <= P["p_b_max"]) & (A <= P["p_a_max"])] = 4
pc[(B >= P["n_b"]) & (A <= 126)] = 2
pc[(L >= P["core_L"]) & (A <= P["core_a_max"]) & (B < P["n_b"] + 8)] = 3
pc[A >= P["field_a"]] = 1
pc[dark] = 0
# the field's colour drifts over the die (pink A~145 at the edges, lavender A~128 in places),
# and lavender pixels pass the cyan p+ test. Field and diffusion are separated by the dark
# oxide steps, so judge whole bright areas: an area whose mean A is field-like (all
# diffusion areas measured have mean A <= 124, field >= 128) is field, except its clearly
# cyan / olive pixels (a stripe joined to the field through a gap in its outline)
_bl, _nb = ndi.label(~dark)
_bA = np.zeros(_nb + 1); _bA[1:] = ndi.mean(A, _bl, np.arange(1, _nb + 1))
# narrow stripes (a diffusion line leaving a contact, 4-8 px) take the colour of their dark
# edges and can look lavender too: only wide areas (half-width >= field_min_halfw) qualify
_dt = cv2.distanceTransform((~dark).astype(np.uint8), cv2.DIST_L2, 3)
_bw = np.zeros(_nb + 1); _bw[1:] = ndi.maximum(_dt, _bl, np.arange(1, _nb + 1))
_fz = (_bA[_bl] >= P["field_comp_a"]) & (_bw[_bl] >= P["field_min_halfw"]) & (A >= P["field_pix_a"]) & ~dark
del _dt
# zones where the colours are swapped (the ROM: its lavender stripes are the diffusion chains)
if OV.get("nofield_polys"):
    _nz = np.zeros(L.shape, np.uint8)
    for poly in OV["nofield_polys"]:
        cv2.fillPoly(_nz, [np.round(np.array(poly, np.float64)).astype(np.int32)], 1)
    _fz &= ~_nz.astype(bool)
pc[_fz] = 1
del _bl, _fz
# areas handled by a dedicated array extractor (e.g. the ROM): no diffusion, no windows
if OV.get("mask_polys"):
    _mk = np.zeros(L.shape, np.uint8)
    for poly in OV["mask_polys"]:
        cv2.fillPoly(_mk, [np.round(np.array(poly, np.float64)).astype(np.int32)], 1)
    pc[_mk.astype(bool)] = 1

# ---------------------------------------------------------------- windows
# openings = bright cores enclosed by an oxide-step ring
creg, ncreg = ndi.label(pc == 3)
carea = ndi.sum(np.ones_like(L), creg, np.arange(1, ncreg + 1))
cA = ndi.mean(A, creg, np.arange(1, ncreg + 1)); cB = ndi.mean(B, creg, np.arange(1, ncreg + 1))
windows = []
k5 = np.ones((5, 5), np.uint8)
for i, sl in enumerate(ndi.find_objects(creg), start=1):
    ar = carea[i - 1]
    y0, y1, x0, x1 = sl[0].start, sl[0].stop, sl[1].start, sl[1].stop
    # big openings are not windows, except long thin gate windows of wide transistors
    if ar < 5 or (ar > 500 and min(y1 - y0, x1 - x0) > P["bar_max_thick"]):
        continue
    Y0, Y1, X0, X1 = max(0, y0 - 4), min(Hh, y1 + 4), max(0, x0 - 4), min(Ww, x1 + 4)
    comp = (creg[Y0:Y1, X0:X1] == i).astype(np.uint8)
    ring = cv2.dilate(comp, k5).astype(bool) & ~comp.astype(bool)
    frac = float(dark[Y0:Y1, X0:X1][ring].mean()) if ring.any() else 0.0
    if frac < P["ring_dark_frac"]:
        continue  # bright patch not enclosed by an oxide step: metal ghost etc.
    windows.append(dict(region=i, x0=x0, y0=y0, x1=x1, y1=y1, cx=(x0 + x1 - 1) / 2, cy=(y0 + y1 - 1) / 2,
                        area=int(ar), a=float(cA[i - 1]), b=float(cB[i - 1]), ring=frac))
# Tiny gate openings. A gate window only 2-3 px across has a core that takes the pink of the field
# around it from the optical blur (A 130-136): it fails the core colour test and the transistor is
# lost (e.g. the inverter p-transistors of the clock-buffer cells at x ~ 8594 on the right). Such a
# window is a small bright spot (L >= tiny_L), 2-5 px thick and at most 8 px long, compact, fully
# enclosed by the oxide step and covered by metal (its gate). It is always a gate; its source and
# drain must lie across its short side (checked with the probes below).
n_tiny = 0
if P["tiny_win"]:
    _wm = np.zeros(L.shape, bool)
    for w in windows:
        _wm[max(0, w["y0"] - 2):w["y1"] + 2, max(0, w["x0"] - 2):w["x1"] + 2] = True
    _Lr = cv2.cvtColor(nm, cv2.COLOR_BGR2LAB)[..., 0]          # unblurred: the blur dims a 2 px core
    _tc = (_Lr >= P["tiny_L"]) & ~dark & ~_wm          # core-coloured specks below the window size too
    # what the diffusion map below will take as diffusion (before the window cores are cut out)
    _pd = (pc == 2) | (pc == 3) | (pc == 4) | ((pc == 5) & (A <= P["other_diff_a_max"]))
    if OV.get("mask_polys"): _tc &= ~_mk.astype(bool)
    _tl, _tn = ndi.label(_tc)
    _Lmt = cv2.cvtColor(cv2.GaussianBlur(mt, (3, 3), 0.8), cv2.COLOR_BGR2LAB)[..., 0]
    # thin windows (bars) found so far: a speck in line with one, a few px past its end, is a piece of
    # the same broken bar (as a gate of its own it took the bar's source / drain and the bar was lost)
    _wb = np.array([(w["x0"], w["y0"], w["x1"], w["y1"]) for w in windows], dtype=np.int64).reshape(-1, 4)
    _ww_, _wh_ = _wb[:, 2] - _wb[:, 0], _wb[:, 3] - _wb[:, 1]
    _hb = _wb[(_wh_ <= 4) & (_ww_ >= 2 * _wh_)]; _vb = _wb[(_ww_ <= 4) & (_wh_ >= 2 * _ww_)]
    for i, sl in enumerate(ndi.find_objects(_tl), start=1):
        if sl is None: continue
        y0, y1, x0, x1 = sl[0].start, sl[0].stop, sl[1].start, sl[1].stop
        h_, w_ = y1 - y0, x1 - x0
        m_ = _tl[sl] == i; a_ = int(m_.sum())
        if a_ < 5 or a_ > 30 or min(h_, w_) < 2 or min(h_, w_) > 5 or max(h_, w_) > 8 or a_ < 0.6 * h_ * w_: continue
        if y0 < 4 or x0 < 4 or y1 > Hh - 4 or x1 > Ww - 4: continue
        if w_ > h_ and len(_hb) and ((np.minimum(_hb[:, 3], y1) > np.maximum(_hb[:, 1], y0)) &
                                     (np.maximum(_hb[:, 0] - x1, x0 - _hb[:, 2]) <= 6)).any(): continue
        if h_ > w_ and len(_vb) and ((np.minimum(_vb[:, 2], x1) > np.maximum(_vb[:, 0], x0)) &
                                     (np.maximum(_vb[:, 1] - y1, y0 - _vb[:, 3]) <= 6)).any(): continue
        comp = (_tl[y0 - 3:y1 + 3, x0 - 3:x1 + 3] == i).astype(np.uint8)
        ring = cv2.dilate(comp, k5).astype(bool) & ~comp.astype(bool)
        fr = float(dark[y0 - 3:y1 + 3, x0 - 3:x1 + 3][ring].mean())
        if fr < P["tiny_ring"]: continue
        if float(_Lmt[sl][m_].mean()) < P["win_metal_L"]: continue
        # a window core is cut out of the diffusion: a bright speck inside a stripe must not split it
        # into a "source" and a "drain" of its own making (a local test: two parts of >= 6 px)
        Y0_, Y1_, X0_, X1_ = max(0, y0 - 6), min(Hh, y1 + 6), max(0, x0 - 6), min(Ww, x1 + 6)
        pd_ = _pd[Y0_:Y1_, X0_:X1_]; cm_ = _tl[Y0_:Y1_, X0_:X1_] == i
        if (pd_ & cm_).any():
            l1_, _ = ndi.label(pd_); l2_, n2_ = ndi.label(pd_ & ~cm_)
            s2_ = ndi.sum(np.ones(l2_.shape), l2_, np.arange(1, n2_ + 1)) if n2_ else []
            split_ = False
            for r_ in np.unique(l1_[cm_ & pd_]):
                parts_ = np.unique(l2_[(l1_ == r_) & (l2_ > 0)])
                if sum(1 for q_ in parts_ if s2_[q_ - 1] >= 6) >= 2: split_ = True; break
            if split_: continue
        ncreg += 1
        creg[sl][m_] = ncreg
        windows.append(dict(region=ncreg, x0=x0, y0=y0, x1=x1, y1=y1, cx=(x0 + x1 - 1) / 2, cy=(y0 + y1 - 1) / 2,
                            area=a_, a=float(A[sl][m_].mean()), b=float(B[sl][m_].mean()), ring=fr, tiny=True))
        n_tiny += 1
    del _tl, _tc, _wm, _Lmt, _Lr, _pd, _wb, _hb, _vb
# shape decides: contacts are squarish openings >= 7 px across; gates are thin (the channel
# length, 2-6 px). A thin elongated opening ("bar") is either the gate of a wide transistor
# (diffusion on both long sides) or a contact lying along a narrow stripe (diffusion only at
# its ends): the probes decide that below.
for w in windows:
    wd, ht = w["x1"] - w["x0"], w["y1"] - w["y0"]
    th, ln = min(wd, ht), max(wd, ht)
    if ln >= P["bar_aspect"] * th and th <= P["bar_max_thick"]:
        w["type"] = "bar"
    elif th >= P["contact_min_thick"]:
        w["type"] = "contact"
    else:
        w["type"] = "gate"
    if w.get("tiny"): w["type"] = "gate"
# a narrow diffusion stripe between the dark oxide steps of its edges (or between two
# neighbouring windows) looks like an opening, but keeps the stripe's colour: cyan (low b)
# for p+. Real contact openings are whitish. Such "contacts" go back to the diffusion.
def _stripe_like(w):
    wd, ht = w["x1"] - w["x0"], w["y1"] - w["y0"]
    asp = max(wd, ht) / max(1, min(wd, ht))
    chroma = ((w["a"] - 128.0) ** 2 + (w["b"] - 128.0) ** 2) ** 0.5   # bare silicon is near grey
    return w["type"] in ("contact", "bar") and chroma >= P["win_chroma_max"]
n_stripe = sum(_stripe_like(w) for w in windows)
windows = [w for w in windows if not _stripe_like(w)]
# In a metal-gate process every gate opening lies under its gate metal, and a contact under
# its line. A small "opening" whose core is dark in the metal photo is a piece of diffusion
# boxed in by the frames of two neighbouring openings (a contact above a gate, two gates in
# series). Measured core brightness: real gates and bars 160-210, these 80-140. Dropping them
# keeps the stripe whole and stops the frame repair below from bridging the two metal lines
# that run above and below such a piece.
_Lm0 = cv2.cvtColor(cv2.GaussianBlur(mt, (3, 3), 0.8), cv2.COLOR_BGR2LAB)[..., 0]
def _uncovered(w):
    if w["type"] not in ("gate", "bar") or P["win_metal_L"] <= 0:
        return False
    core = creg[w["y0"]:w["y1"], w["x0"]:w["x1"]] == w["region"]
    return float(_Lm0[w["y0"]:w["y1"], w["x0"]:w["x1"]][core].mean()) < P["win_metal_L"]
n_uncov = sum(_uncovered(w) for w in windows)
windows = [w for w in windows if not _uncovered(w)]
# Contact pads whose cut reads dark. A contact on a diffusion pad (a stripe's widened end) is a
# compact area fully enclosed by a thick dark ring: the pad's edge and the cut's step merge. In many
# pads the cut's floor is grey-blue (L 100-130, a residue of the removed aluminium), not the bright
# core openings are found by: 1110 pads under metal had no contact chip-wide (among them the drivers
# of the ROM's page-select lines). Such an area (>= contact_min_thick across, squarish, not on a
# window) under bright metal (the pad of a line) is a contact. Diffusion pieces boxed in by the
# frames of two gates in series look the same in the no-metal photo but have no metal over them
# (the two gate lines are separated there): 1352 such areas, metal L mostly 90-130.
n_pad = 0
if P["pad_contacts"]:
    _wm = np.zeros(L.shape, bool)
    for w in windows:
        _wm[max(0, w["y0"] - 1):w["y1"] + 1, max(0, w["x0"] - 1):w["x1"] + 1] = True
    _pl, _pn = ndi.label(~dark)
    _par = ndi.sum(np.ones(L.shape, np.float32), _pl, np.arange(1, _pn + 1))
    for i, sl in enumerate(ndi.find_objects(_pl), start=1):
        if sl is None: continue
        a_ = _par[i - 1]
        if a_ < P["pad_min_area"] or a_ > P["pad_max_area"]: continue
        y0, y1, x0, x1 = sl[0].start, sl[0].stop, sl[1].start, sl[1].stop
        h_, w_ = y1 - y0, x1 - x0
        th, ln = min(h_, w_), max(h_, w_)
        if th < P["contact_min_thick"] or ln > P["pad_aspect"] * th or a_ < P["pad_fill"] * h_ * w_: continue
        if y0 < 3 or x0 < 3 or y1 > Hh - 3 or x1 > Ww - 3: continue
        m_ = _pl[sl] == i
        if _wm[sl][m_].mean() > 0.2: continue
        comp = (_pl[y0 - 3:y1 + 3, x0 - 3:x1 + 3] == i).astype(np.uint8)
        ring = cv2.dilate(comp, k5).astype(bool) & ~comp.astype(bool)
        if dark[y0 - 3:y1 + 3, x0 - 3:x1 + 3][ring].mean() < P["pad_ring"]: continue
        if _Lm0[sl][m_].mean() < P["pad_metal_L"]: continue
        ncreg += 1
        creg[sl][m_] = ncreg
        windows.append(dict(region=ncreg, x0=x0, y0=y0, x1=x1, y1=y1, cx=(x0 + x1 - 1) / 2, cy=(y0 + y1 - 1) / 2,
                            area=int(a_), a=float(A[sl][m_].mean()), b=float(B[sl][m_].mean()), ring=1.0,
                            type="contact", pad=True))
        n_pad += 1
    del _pl, _wm, _par
win_core = np.isin(creg, [w["region"] for w in windows])

# ---------------------------------------------------------------- diffusion regions
# field colour drifts over the die (pinkish A>=136 at the edges, lavender A 126-134 in the
# RAM); bright pixels that are not clearly cyan / olive / white count as field
diff = ((pc == 2) | (pc == 4) | ((pc == 3) & (A <= P["core_diff_a_max"])) |
        ((pc == 5) & (A <= P["other_diff_a_max"]))) & ~win_core
diff = morphology.remove_small_objects(diff, max_size=6)

# outline-only diffusion wires. Inside the p-well at the top right (x ~ 7900..8560, y ~ 940..1150)
# four crossunders run under the metal bus from contacts at x ~ 7942 down to contacts at y ~ 1130;
# the oxide over them has the well field's colour, so they show only as their dark outlines (two
# oxide steps) and the colour classes miss them (the clock line they carry lost its driver). A thin
# channel of non-dark pixels closed all round by dark outline, mostly unclassified and holding no
# window, is taken as diffusion when what lies beyond its outline is not diffusion: a field island
# boxed in between diffusion lines (common in the PLA) has diffusion all round it.
ow_mask = np.zeros(L.shape, bool); n_ow = 0
if P["owire"]:
    _ol, _on = ndi.label(~dark)
    _oi = np.arange(1, _on + 1)
    _oa = ndi.sum(np.ones(L.shape, np.float32), _ol, _oi)
    _ou = ndi.sum((~diff).astype(np.float32), _ol, _oi)
    _ohw = ndi.maximum(cv2.distanceTransform((~dark).astype(np.uint8), cv2.DIST_L2, 5), _ol, _oi)
    _cands = []
    for i, sl in enumerate(ndi.find_objects(_ol), start=1):
        if sl is None: continue
        a_, hw_ = _oa[i - 1], _ohw[i - 1]
        if a_ < P["ow_min_area"] or a_ > P["ow_max_area"] or hw_ < P["ow_min_hw"] or hw_ > P["ow_max_hw"]: continue
        if _ou[i - 1] < P["ow_unl"] * a_: continue
        if a_ / (2 * hw_) < max(P["ow_min_len"], P["ow_aspect"] * 2 * hw_): continue
        if win_core[sl][_ol[sl] == i].any(): continue
        # not inside an array left to its own extractor (the ROM: the field strips between the masked
        # chains have no diffusion beyond their outline and would all pass)
        if OV.get("mask_polys") and _mk[sl][_ol[sl] == i].any(): continue
        _cands.append((i, sl))
    _cm = np.isin(_ol, [i for i, _ in _cands])
    for i, sl in _cands:
        y0, y1, x0, x1 = max(0, sl[0].start - 7), min(Hh, sl[0].stop + 7), max(0, sl[1].start - 7), min(Ww, sl[1].stop + 7)
        lo_ = _ol[y0:y1, x0:x1]
        c_ = (lo_ == i).astype(np.uint8)
        out_ = cv2.dilate(c_, np.ones((13, 13), np.uint8)).astype(bool) & ~cv2.dilate(c_, k5).astype(bool)
        # beyond the outline: diffusion, or another such channel (an island between two of them)
        if (diff[y0:y1, x0:x1] | (_cm[y0:y1, x0:x1] & (lo_ != i)))[out_].mean() > P["ow_out_diff"]: continue
        m_ = c_.astype(bool)
        npx = int(((pc[y0:y1, x0:x1] == 2) & m_).sum()); ppx = int(((pc[y0:y1, x0:x1] == 4) & m_).sum())
        if min(npx, ppx) > 0.25 * (npx + ppx) and npx + ppx > 20: continue   # one shape is n or p
        ow_mask[y0:y1, x0:x1] |= m_; n_ow += 1
    diff |= ow_mask
    del _ol, _cm
reg, nreg = ndi.label(diff)
idx = np.arange(1, nreg + 1)
area = ndi.sum(np.ones_like(L), reg, idx)
n_pure = ndi.sum((pc == 2).astype(np.float32), reg, idx)
p_pure = ndi.sum((pc == 4).astype(np.float32), reg, idx)
n_cnt = ndi.sum(((pc == 2) | ((pc == 5) & (B >= 120))).astype(np.float32), reg, idx)
p_cnt = ndi.sum(((pc == 4) | ((pc == 5) & (B < 120))).astype(np.float32), reg, idx)
rcls = np.empty(nreg + 1, dtype=object); rcls[0] = "none"
mixed = []
for i in range(nreg):
    tot = n_cnt[i] + p_cnt[i]
    if tot < 4:
        rcls[i + 1] = "other"            # only bright pixels: pale non-diffusion patch
    else:
        rcls[i + 1] = "n" if n_cnt[i] >= p_cnt[i] else "p"
        if min(n_cnt[i], p_cnt[i]) > 0.25 * tot and tot > 60:
            mixed.append(i + 1)
if n_ow:   # outline wires have the field's colour: typed by the well map below
    _owr = ndi.sum(ow_mask.astype(np.float32), reg, idx)
    for i in range(nreg):
        if _owr[i] > 0.5 * area[i] and rcls[i + 1] == "other": rcls[i + 1] = "p"
objs = ndi.find_objects(reg)
mA = ndi.mean(A, reg, idx); mB = ndi.mean(B, reg, idx)

# ---------------------------------------------------------------- p-wells
# every p-well is enclosed by a p+ guard ring: a large diffusion loop. Close
# small gaps in the loop and fill it -> well mask. NMOS inside, PMOS outside.
well = np.zeros(L.shape, bool)
ring_regions = []
for i, sl in enumerate(objs, start=1):
    if sl is None: continue
    hh, ww = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
    if hh < P["well_min"] or ww < P["well_min"]: continue
    r = (reg == i).astype(np.uint8)
    for k in (1, 5, 9, 13, 17, 21, 25, 29):
        c = cv2.morphologyEx(r, cv2.MORPH_CLOSE, np.ones((k, k), np.uint8)) if k > 1 else r
        f = ndi.binary_fill_holes(c)
        if f.sum() > 3 * c.sum(): break
    if f.sum() > 3 * c.sum():
        well |= f; ring_regions.append(i)
for i in range(1, nreg + 1):
    if P["type_by"] == "well" and rcls[i] in ("n", "p"):
        sl = objs[i - 1]
        inside = well[sl][reg[sl] == i].mean()
        rcls[i] = "p" if i in ring_regions else ("n" if inside > 0.5 else "p")

def ttype_of(w, s_key, d_key):
    """transistor type: p-well map (well mode) or the colour of its source/drain
    diffusion (olive n+ / cyan p+), pure-colour pixels of both regions voting"""
    if P["type_by"] == "well":
        return "n" if well[int(round(w["cy"])), int(round(w["cx"]))] else "p"
    nv = pv = 0.0
    for k in (s_key, d_key):
        if k and k[0] == "D":
            nv += n_pure[k[1] - 1]; pv += p_pure[k[1] - 1]
    if nv + pv < 4: return "?"
    return "n" if nv > pv else "p"
mixed = []

# manual corrections ---------------------------------------------------------
def near(w, x, y, r=6):
    return abs(w["cx"] - x) <= r and abs(w["cy"] - y) <= r
for x, y in OV.get("drop_windows", []):
    windows = [w for w in windows if not near(w, x, y)]
for r in OV.get("retype_windows", []):
    for w in windows:
        if near(w, r["x"], r["y"]):
            w["type"] = r["type"]; w["manual"] = "retyped"
for r in OV.get("add_windows", []):
    hw = r.get("hw", 3)
    windows.append(dict(region=0, x0=r["x"] - hw, y0=r["y"] - hw, x1=r["x"] + hw + 1, y1=r["y"] + hw + 1, cx=r["x"], cy=r["y"],
                        area=0, a=0, b=0, ring=1, type=r["type"], manual="added"))
windows.sort(key=lambda w: (round(w["cy"]), w["cx"]))
for k, w in enumerate(windows):
    w["id"] = k

# ---------------------------------------------------------------- metal
labm = cv2.cvtColor(cv2.GaussianBlur(mt, (3, 3), 0.8), cv2.COLOR_BGR2LAB)
Lm = labm[..., 0]
# Aluminium follows the oxide topography: every oxide step (dark outline in the
# no-metal photo) draws a dark bar across the metal. Repair the metal brightness
# only at those step locations (grey closing), so real gaps between lines stay.
# orientation of the step (structure tensor of the no-metal photo): a vertical
# step crossing a horizontal metal line is bridged horizontally and vice versa.
gx = cv2.Sobel(L, cv2.CV_32F, 1, 0); gy = cv2.Sobel(L, cv2.CV_32F, 0, 1)
vert_edge = cv2.GaussianBlur(gx * gx, (0, 0), 2.5) > cv2.GaussianBlur(gy * gy, (0, 0), 2.5)
cH = cv2.morphologyEx(Lm, cv2.MORPH_CLOSE, np.ones((1, 11), np.uint8))
cV = cv2.morphologyEx(Lm, cv2.MORPH_CLOSE, np.ones((11, 1), np.uint8))
_dk = (L < P["dark_L"] + P["step_add"]).astype(np.uint8)
step = cv2.dilate(_dk, np.ones((3, 3), np.uint8)).astype(bool)
# metal is ~190-210; the field between dense lines can reach 150-158, so the threshold is 170.
# Shallow dips inside a line (weak steps, 1-4 px, still >= metal_shallow_L) are filled when
# bright metal lies within 2 px on both sides along a row or a column. Real gaps between lines
# have dark edges (~100-115) and stay open.
metal = Lm >= P["metal_L"]
_cH5 = cv2.morphologyEx(Lm, cv2.MORPH_CLOSE, np.ones((1, 5), np.uint8))
_cV5 = cv2.morphologyEx(Lm, cv2.MORPH_CLOSE, np.ones((5, 1), np.uint8))
metal |= (Lm >= P["metal_shallow_L"]) & ((_cH5 >= P["metal_L"]) | (_cV5 >= P["metal_L"]))
del _cH5, _cV5
# base repair (validated on the pilot): the step mask widened by 1 px
_old = (step & vert_edge & (cH >= P["metal_L"])) | (step & ~vert_edge & (cV >= P["metal_L"]))
# the photos are registered to ~2-3 px only and the dark bar in the metal photo is wider
# than the step line: also widen the step ALONG the bridging direction (step_dil). These
# extra bridges must look like a line crossing the step: a short bar (bar_max_len) whose
# ends coincide with the line's edges (no metal bar_cap px beyond its ends on either side)
_sV = step | cv2.dilate(_dk, np.ones((P["step_dil"], 1), np.uint8)).astype(bool)
_sH = step | cv2.dilate(_dk, np.ones((1, P["step_dil"]), np.uint8)).astype(bool)
addH = _sH & vert_edge & ~metal & ~_old & (cH >= P["metal_L"])
addV = _sV & ~vert_edge & ~metal & ~_old & (cV >= P["metal_L"])
_cap = P["bar_cap"]
_caplog = [] if os.environ.get("EXTRACT_CAPLOG") else None
_oneside = []          # accepted bridges with metal going on past one end only (candidates, see below)
for _add, _ax in ((addH, 0), (addV, 1)):
    _lab, _n = ndi.label(_add)
    for _k, _s in enumerate(ndi.find_objects(_lab), 1):
        if _s is None: continue
        r0, r1, c0, c1 = _s[0].start, _s[0].stop, _s[1].start, _s[1].stop
        bad = _s[_ax].stop - _s[_ax].start > P["bar_max_len"]
        cont = None
        if not bad:
            # beyond both ends of the bar, on each side of the step: metal there means the line on
            # that side goes on past the bar. Both sides going on = two parallel lines facing each
            # other across a gap (no bridge). One side only = a line ending on another one (an L or
            # T junction over a step, e.g. a gate stub leaving a vertical line): bridge it
            if _ax == 1: sides = [[(rr, cc) for cc in (c0 - _cap, c1 - 1 + _cap)] for rr in (r0 - 2, r1 + 1)]
            else: sides = [[(rr, cc) for rr in (r0 - _cap, r1 - 1 + _cap)] for cc in (c0 - 2, c1 + 1)]
            cont = [any(0 <= rr < Hh and 0 <= cc < Ww and metal[rr, cc] for rr, cc in sd) for sd in sides]
            bad = all(cont) if P["bar_cap_one_side"] else any(cont)
        if _caplog is not None and cont is not None and any(cont) and not all(cont):
            _caplog.append(dict(ax=_ax, r0=int(r0), r1=int(r1), c0=int(c0), c1=int(c1), cont=[bool(c) for c in cont],
                                kept=not bad, minL=int(Lm[r0:r1, c0:c1].min()), meanL=float(Lm[r0:r1, c0:c1].mean())))
        if bad: _add[_s][_lab[_s] == _k] = False
        elif P["bar_cap_cand"] and cont is not None and any(cont):
            _oneside.append((_ax, _s, _lab[_s] == _k))
if _caplog is not None: json.dump(_caplog, open(os.path.join(d, "dbg_capbridges.json"), "w"))
# A one-side bridge (a line ending on another one over a step) that joins two separate metal
# parts is only a candidate: drawn unconditionally, some joined two driven nets (VDD and a big
# local bus merged through one). Such bridges are left out of the metal and written to the
# netlist ("cand": one point in each part); egraph.py accepts each unless it would join two nets
# that both carry sources/drains, or put a gate on its own source/drain. One-side bridges that
# join nothing new (fringe along a line edge) stay in the metal.
_cand_pts = []
if _oneside:
    _base = metal | _old | addH | addV
    for _ax, _s, _m in _oneside: _base[_s][_m] = False
    _R, _mp = 25, P["cand_min_part"]
    for _ax, _s, _m in _oneside:
        r0, r1, c0, c1 = _s[0].start, _s[0].stop, _s[1].start, _s[1].stop
        y0_, y1_, x0_, x1_ = max(0, r0 - _R), min(Hh, r1 + _R), max(0, c0 - _R), min(Ww, c1 + _R)
        _w = _base[y0_:y1_, x0_:x1_]
        _l, _ = ndi.label(_w)
        _bm = np.zeros(_w.shape, bool); _bm[r0 - y0_:r1 - y0_, c0 - x0_:c1 - x0_] = _m
        _ring = ndi.binary_dilation(_bm, np.ones((3, 3), bool)) & ~_bm & _w
        _parts = [int(p) for p in np.unique(_l[_ring]) if p > 0]
        if len(_parts) < 2: continue
        _ar = ndi.sum(np.ones(_l.shape), _l, _parts)
        _big = sorted([(a_, p) for a_, p in zip(_ar, _parts) if a_ >= _mp], reverse=True)
        if len(_big) < 2: continue
        (addH if _ax == 0 else addV)[_s][_m] = False
        _cy, _cx = (r0 + r1 - 1) / 2, (c0 + c1 - 1) / 2
        _pts = []
        for _a, p in _big[:2]:
            ys_, xs_ = np.nonzero(_ring & (_l == p))
            k_ = int(((ys_ + y0_ - _cy) ** 2 + (xs_ + x0_ - _cx) ** 2).argmin())
            _pts.append((int(xs_[k_] + x0_), int(ys_[k_] + y0_)))
        _cand_pts.append((_pts[0], _pts[1], _cx, _cy))
    del _base
if os.environ.get("EXTRACT_DUMP"): np.savez_compressed(os.path.join(d, "dbg_bridge.npz"), old=_old, addH=addH, addV=addV, pre=metal, Lm=Lm)
metal |= _old | addH | addV
del addH, addV, cH, cV, gx, gy, _old, _sV, _sH, _dk
metal = morphology.remove_small_holes(metal, max_size=80)
metal = morphology.remove_small_objects(metal, max_size=25)
# metal dips into every opening: bridge the dark frames drawn by the openings
if os.environ.get("EXTRACT_DUMP"): np.savez_compressed(os.path.join(d, "dbg_metal0.npz"), metal=metal, Lm=Lm)
metal_u8 = metal.astype(np.uint8)
def metal_ray(cx, cy, dx, dy, skip=0, maxd=16):
    """distance to the first metal pixel along a ray (2 of 3 parallel rays must agree).
    The first `skip` steps lie inside the opening's own box (+1 px): the bright metal at the
    bottom of the dip is cut off from the line by the step's dark outline, so it must not stop
    the ray (it did, and the bridge then covered only the dip and left the line cut)."""
    ds = []
    if skip:
        # past the box only the step's dark outline (a few px) may separate the dip from the line;
        # metal further out is another line (a contact pad reached the next line 10 px away)
        maxd = min(maxd, skip + P["ray_frame_max"])
    for off in (-1, 0, 1):
        for s_ in range(1, maxd + 1):
            xx = cx + dx * s_ + (off if dy else 0); yy = cy + dy * s_ + (off if dx else 0)
            if not (0 <= xx < Ww and 0 <= yy < Hh): break
            if s_ <= skip: continue
            if metal[yy, xx]:
                ds.append(s_); break
    return int(np.median(ds)) if len(ds) >= 2 else None
for w in windows:
    cx, cy = int(round(w["cx"])), int(round(w["cy"]))
    _sk = P["ray_skip_box"]
    dl = metal_ray(cx, cy, -1, 0, (cx - int(w["x0"]) + 1) if _sk else 0)
    dr = metal_ray(cx, cy, 1, 0, (int(w["x1"]) - 1 - cx + 1) if _sk else 0)
    du = metal_ray(cx, cy, 0, -1, (cy - int(w["y0"]) + 1) if _sk else 0)
    dd = metal_ray(cx, cy, 0, 1, (int(w["y1"]) - 1 - cy + 1) if _sk else 0)
    w["metal_sides"] = int(sum(v is not None for v in (dl, dr, du, dd)))
    # the aluminium runs straight through an opening: bridge between the hits,
    # along ONE axis only and only across the width of the window frame
    span = P["bridge_span"]
    hz = (dl + dr) if (dl and dr and dl + dr <= span) else None
    vt = (du + dd) if (du and dd and du + dd <= span) else None
    if hz and vt:
        if hz <= vt: vt = None
        else: hz = None
    if os.environ.get("EXTRACT_BRIDGELOG"):
        print("bridge", w["type"], cx, cy, w["x1"] - w["x0"], w["y1"] - w["y0"], dl, dr, du, dd, "hz" if hz else ("vt" if vt else "-"), round(w["a"], 1), round(w["b"], 1), round(w["ring"], 2), w["area"],
              round(float(metal[w["y0"]:w["y1"], w["x0"]:w["x1"]][creg[w["y0"]:w["y1"], w["x0"]:w["x1"]] == w["region"]].mean()), 2),
              round(float(Lm[w["y0"]:w["y1"], w["x0"]:w["x1"]][creg[w["y0"]:w["y1"], w["x0"]:w["x1"]] == w["region"]].mean()), 1))
    if hz:
        cv2.rectangle(metal_u8, (cx - dl, cy - 2), (cx + dr, cy + 2), 1, -1)
    elif vt:
        cv2.rectangle(metal_u8, (cx - 2, cy - du), (cx + 2, cy + dd), 1, -1)
    else:
        # line end over the opening: connect the single nearest side to the centre
        cand = [(v, k) for v, k in ((dl, "l"), (dr, "r"), (du, "u"), (dd, "d")) if v and v <= span // 2 + 2]
        if cand:
            v, k = min(cand)
            if k == "l": cv2.rectangle(metal_u8, (cx - v, cy - 2), (cx, cy + 2), 1, -1)
            if k == "r": cv2.rectangle(metal_u8, (cx, cy - 2), (cx + v, cy + 2), 1, -1)
            if k == "u": cv2.rectangle(metal_u8, (cx - 2, cy - v), (cx + 2, cy), 1, -1)
            if k == "d": cv2.rectangle(metal_u8, (cx - 2, cy), (cx + 2, cy + v), 1, -1)
# manual corrections of the metal layer (each one counts as an edit in the pilot)
for x1, y1, x2, y2 in OV.get("metal_links", []):
    cv2.line(metal_u8, (int(x1), int(y1)), (int(x2), int(y2)), 1, 3)
for x1, y1, x2, y2 in OV.get("metal_cuts", []):
    cv2.line(metal_u8, (int(x1), int(y1)), (int(x2), int(y2)), 0, 2)
metal = metal_u8.astype(bool)
if os.environ.get("EXTRACT_DUMP"): np.savez_compressed(os.path.join(d, "dbg_metal1.npz"), metal=metal)
mreg, nm_reg = ndi.label(metal)
cand_out = []          # candidate one-side bridges: [label a, label b, xa, ya, xb, yb, cx, cy] (tile-local)
for (xa, ya), (xb, yb), cx_, cy_ in _cand_pts:
    def _lab_at(x, y):
        if mreg[y, x]: return int(mreg[y, x])
        v = mreg[max(0, y - 1):y + 2, max(0, x - 1):x + 2].ravel(); v = v[v > 0]
        return int(Counter(v.tolist()).most_common(1)[0][0]) if len(v) else 0
    la, lb = _lab_at(xa, ya), _lab_at(xb, yb)
    if la and lb and la != lb: cand_out.append([la, lb, xa, ya, xb, yb, round(cx_, 1), round(cy_, 1)])

def metal_at(w):
    cx, cy = int(round(w["cx"])), int(round(w["cy"]))
    v = mreg[max(0, cy - 2):cy + 3, max(0, cx - 2):cx + 3].ravel()
    v = v[v > 0]
    return int(Counter(v.tolist()).most_common(1)[0][0]) if len(v) else 0

# ---------------------------------------------------------------- connectivity
parent = {}
def find(a):
    parent.setdefault(a, a)
    while parent[a] != a:
        parent[a] = parent[parent[a]]; a = parent[a]
    return a
def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb: parent[rb] = ra

is_diff = lambda c: c in ("n", "p")

def probe(w, dx, dy, shift=0):
    """walk from the opening edge outward; return (first diffusion region hit, distance)
    or ("field", d) / ("edge", d) / (None, None).
    A sliver (< min_sd_area) right at the window is usually a piece of the window's own
    bright frame: the ray looks past it through dark frame pixels and takes a real region
    behind it if there is one, otherwise the sliver. `shift` moves the three rays sideways."""
    hits = Counter(); dist = defaultdict(list)
    for off in (-1, 0, 1):
        if dx:
            x = w["x1"] - 1 if dx > 0 else w["x0"]; y = int(round(w["cy"])) + off + shift
        else:
            y = w["y1"] - 1 if dy > 0 else w["y0"]; x = int(round(w["cx"])) + off + shift
        if not (0 <= x < Ww and 0 <= y < Hh): continue
        small, got = None, False
        for s_ in range(1, P["probe_max"] + 1):
            xx, yy = x + dx * s_, y + dy * s_
            if not (0 <= xx < Ww and 0 <= yy < Hh):
                if small is None:
                    hits["edge"] += 1; dist["edge"].append(s_); got = True
                break
            r = reg[yy, xx]
            if r and is_diff(rcls[r]):
                if area[r - 1] >= P["min_sd_area"] or (small is not None and int(r) == small[0]) and False:
                    hits[int(r)] += 1; dist[int(r)].append(s_); got = True; break
                if small is None: small = (int(r), s_)
                continue
            if small is not None:
                if pc[yy, xx] != 0: break
                continue
            if pc[yy, xx] == 1:
                hits["field"] += 1; dist["field"].append(s_); got = True; break
        if not got and small is not None:
            hits[small[0]] += 1; dist[small[0]].append(small[1])
    if not hits: return (None, None)
    best, cnt = hits.most_common(1)[0]
    return (best, float(np.mean(dist[best]))) if cnt >= 2 else (None, None)

def probe_shifted(w, dx, dy, other):
    """the probe's rays shifted sideways by 2..probe_shift px (nearest first, both ways): a region
    of the class of `other` (the source / drain found on the opposite side), not `other` itself"""
    for sh in range(2, P["probe_shift"] + 1):
        for sg in (-1, 1):
            r, dist_ = probe(w, dx, dy, shift=sg * sh)
            if isinstance(r, int) and r != other and rcls[r] == rcls[other] and area[r - 1] >= P["min_sd_area"]:
                return r, dist_
    return None, None

def probe_contact(w, dx, dy):
    """the rays run from the gate's edge through its dark frame straight into a contact's opening
    (no diffusion or field between): the source / drain is the diffusion under that contact, which
    the opening covers (PLA input inverters, lower row, e.g. (7675,2366)). Returns the contact."""
    hit = Counter(); own = w.get("region", 0)
    for off in (-1, 0, 1):
        if dx:
            x = w["x1"] - 1 if dx > 0 else w["x0"]; y = int(round(w["cy"])) + off
        else:
            y = w["y1"] - 1 if dy > 0 else w["y0"]; x = int(round(w["cx"])) + off
        for s_ in range(1, P["probe_max"] + 1):
            xx, yy = x + dx * s_, y + dy * s_
            if not (0 <= xx < Ww and 0 <= yy < Hh): break
            if win_core[yy, xx] and creg[yy, xx] != own:
                cw = win_by_region.get(int(creg[yy, xx]))
                if cw is not None and cw["type"] == "contact": hit[id(cw)] += 1; _cw_obj[id(cw)] = cw
                break
            if (reg[yy, xx] and is_diff(rcls[reg[yy, xx]])) or pc[yy, xx] == 1: break
    if not hit: return None
    k, cnt = hit.most_common(1)[0]
    return _cw_obj[k] if cnt >= 2 else None
_cw_obj = {}

def sd_depth(w, dx, dy, r):
    """how deep region r reaches along rays from the opening's edge (max over 3 parallel rays),
    counting its pixels from the first one met"""
    best = 0
    for off in (-1, 0, 1):
        if dx:
            x = w["x1"] - 1 if dx > 0 else w["x0"]; y = int(round(w["cy"])) + off
        else:
            y = w["y1"] - 1 if dy > 0 else w["y0"]; x = int(round(w["cx"])) + off
        n, seen = 0, False
        for s_ in range(1, P["probe_max"] + 10):
            xx, yy = x + dx * s_, y + dy * s_
            if not (0 <= xx < Ww and 0 <= yy < Hh): break
            if reg[yy, xx] == r:
                n += 1; seen = True
            elif seen:
                break
        best = max(best, n)
    return best

def contact_probe(w):
    """diffusion regions behind a contact's oxide frame: rays from every pixel of
    the opening's edge, straight outward, stopping at field oxide; a region
    counts when at least two rays reach it (the stripe may be narrower than
    the contact and off its centre)"""
    found, small = Counter(), Counter()
    own, padw = w.get("region", 0), bool(w.get("pad"))
    for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
        offs = range(w["x0"], w["x1"]) if dy else range(w["y0"], w["y1"])
        for o in offs:
            if dy: x, y = o, (w["y1"] - 1 if dy > 0 else w["y0"])
            else: x, y = (w["x1"] - 1 if dx > 0 else w["x0"]), o
            rim = 0
            for s_ in range(1, P["contact_reach"] + 1):
                xx, yy = x + dx * s_, y + dy * s_
                if not (0 <= xx < Ww and 0 <= yy < Hh): break
                # a dark-cut pad's rays do not cross another opening: a gate in line with the pad
                # has the transistor's other side behind it, not this contact's diffusion
                if padw and win_core[yy, xx] and creg[yy, xx] != own: break
                r = reg[yy, xx]
                if r and is_diff(rcls[r]):
                    if area[r - 1] >= P["contact_min_reg"]:
                        found[int(r)] += 1; break
                    # a fragment of the frame's bright rim: note it, look past it
                    small[int(r)] += 1
                    continue
                # only through the dark oxide frame and its pale rim (class 5: between the
                # frame and a narrow stripe the colour is neither diffusion nor field). The
                # frame's bright inner rim may also take a diffusion colour (classes 2-4)
                # without belonging to any region: up to contact_rim such pixels are passed
                if pc[yy, xx] in (0, 5): continue
                if pc[yy, xx] == 1: break
                rim += 1
                if rim > P["contact_rim"]: break
    res = [r for r, c in found.most_common() if c >= 2]
    # fragments of the frame's bright rim are not the contacted diffusion; take one only
    # when there is nothing else
    return res or [r for r, c in small.most_common(1) if c >= 2]

def side_regions(w, dx, dy):
    """contact_probe's rays on one side of the opening only: the regions reached by >= 2 rays"""
    found = Counter()
    offs = range(w["x0"], w["x1"]) if dy else range(w["y0"], w["y1"])
    for o in offs:
        if dy: x, y = o, (w["y1"] - 1 if dy > 0 else w["y0"])
        else: x, y = (w["x1"] - 1 if dx > 0 else w["x0"]), o
        rim = 0
        for s_ in range(1, P["contact_reach"] + 1):
            xx, yy = x + dx * s_, y + dy * s_
            if not (0 <= xx < Ww and 0 <= yy < Hh): break
            r = reg[yy, xx]
            if r and is_diff(rcls[r]):
                if area[r - 1] >= P["contact_min_reg"]:
                    found[int(r)] += 1; break
                continue
            if pc[yy, xx] in (0, 5): continue
            if pc[yy, xx] == 1: break
            rim += 1
            if rim > P["contact_rim"]: break
    return [r for r, c in found.most_common() if c >= 2]

# a metal line crossing a diffusion stripe leaves a pale "ghost" (diffusion colour shifted
# towards the field's) that cuts the stripe; such small ghost patches under metal, away from
# any window, are given to the stripe they touch (and bridge it when they touch two pieces
# of the same type), so probes and connectivity see the stripe as continuous
ghost = (pc == 5) & (A > P["other_a_max"]) & (A <= P["ghost_a_max"]) & metal &         ~cv2.dilate(win_core.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
glab, ng = ndi.label(ghost)
ghost_unions, n_ghost = [], 0
for i, sl in enumerate(ndi.find_objects(glab), start=1):
    if sl is None or sl[0].stop - sl[0].start > 14 or sl[1].stop - sl[1].start > 14: continue
    y0_, y1_, x0_, x1_ = max(0, sl[0].start - 2), sl[0].stop + 2, max(0, sl[1].start - 2), sl[1].stop + 2
    comp = glab[y0_:y1_, x0_:x1_] == i
    ringm = cv2.dilate(comp.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    rs = sorted({int(r) for r in reg[y0_:y1_, x0_:x1_][ringm].tolist() if r and is_diff(rcls[r]) and area[r - 1] >= P["min_sd_area"]})
    if len(rs) in (1, 2) and len({rcls[r] for r in rs}) == 1:
        sub = reg[y0_:y1_, x0_:x1_]; sub[comp & (sub == 0)] = rs[0]; n_ghost += 1
        if len(rs) == 2: ghost_unions.append((rs[0], rs[1], (x0_ + x1_) / 2, (y0_ + y1_) / 2))

# metal ghosts, second pass (geometry, not colour): the trace of a metal line across a
# stripe can be as pink as the field (A up to ~136) and is then missed above. A real end of a
# diffusion area is an oxide step (dark outline); the trace has none. Gaps of up to ghost_gap
# px along a row or a column are filled with non-dark pixels away from every window, and a
# filled patch is kept only if it joins two or more diffusion areas of one type (n-n / p-p).
n_ghost_px = 0
if P["ghost_gap"] > 0:
    _wmask = np.zeros(L.shape, bool)
    for w in windows:
        _wmask[max(0, int(w["y0"]) - 2):int(w["y1"]) + 2, max(0, int(w["x0"]) - 2):int(w["x1"]) + 2] = True
    _md = cv2.dilate(metal.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)   # photos registered to 2-3 px
    _gg = int(P["ghost_gap"]); _kept = np.zeros(L.shape, bool)
    # rows and columns separately: a trace crossing a stripe is thin along the stripe
    for _ker in (np.ones((1, _gg), np.uint8), np.ones((_gg, 1), np.uint8)):
        _add = cv2.morphologyEx((reg > 0).astype(np.uint8), cv2.MORPH_CLOSE, _ker).astype(bool)
        _add &= (reg == 0) & ~dark & ~win_core & ~_wmask
        _al, _an = ndi.label(_add)
        for _k, _s in enumerate(ndi.find_objects(_al), 1):
            if _s is None: continue
            _y0, _y1 = max(0, _s[0].start - 2), _s[0].stop + 2; _x0, _x1 = max(0, _s[1].start - 2), _s[1].stop + 2
            _c = _al[_y0:_y1, _x0:_x1] == _k
            _m = cv2.dilate(_c.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
            # the trace lies under a metal line, and is boxed in by the stripe: its rim is
            # diffusion (the two stripe ends) or dark oxide steps (the stripe's edges), not field
            _ring = _m & ~_c
            if os.environ.get("EXTRACT_GHOSTLOG"):
                print("ghostpatch", _x0 + 2, _y0 + 2, int(_c.sum()), round(float(_md[_y0:_y1, _x0:_x1][_c].mean()), 2),
                      round(float((dark[_y0:_y1, _x0:_x1] | (reg[_y0:_y1, _x0:_x1] > 0))[_ring].mean()), 2))
            if _md[_y0:_y1, _x0:_x1][_c].mean() < P["ghost_metal_frac"]: continue
            if (dark[_y0:_y1, _x0:_x1] | (reg[_y0:_y1, _x0:_x1] > 0))[_ring].mean() < P["ghost_ring_frac"]: continue
            _rs = sorted({int(r) for r in reg[_y0:_y1, _x0:_x1][_m].tolist()
                          if r and is_diff(rcls[r]) and area[r - 1] >= P["min_sd_area"]})
            if len(_rs) >= 2 and len({rcls[r] for r in _rs}) == 1:
                _sub = reg[_y0:_y1, _x0:_x1]; _sub[_c & (_sub == 0)] = _rs[0]; n_ghost_px += int(_c.sum())
                _kept[_y0:_y1, _x0:_x1] |= _c
                for r in _rs[1:]: ghost_unions.append((_rs[0], r, (_x0 + _x1) / 2, (_y0 + _y1) / 2))
    if os.environ.get("EXTRACT_DUMP"): np.savez_compressed(os.path.join(d, "dbg_ghost2.npz"), kept=_kept)
    del _wmask, _md, _add, _al, _kept

def key_at(layer, x, y):
    """diffusion region ("D") or metal component ("M") under a point"""
    x, y = int(round(x)), int(round(y))
    if layer == "M":
        v = mreg[max(0, y - 1):y + 2, max(0, x - 1):x + 2].ravel(); v = v[v > 0]
        return ("M", int(Counter(v.tolist()).most_common(1)[0][0])) if len(v) else None
    v = [r for r in reg[max(0, y - 1):y + 2, max(0, x - 1):x + 2].ravel().tolist() if r and is_diff(rcls[r])]
    return ("D", int(Counter(v).most_common(1)[0][0])) if v else None
def window_features(w):
    """debug (EXTRACT_CONTLOG): what surrounds an opening - probes in 4 directions, the regions a
    contact would join, and the pixel classes along the centre row / column outward"""
    _ch = "#.nop?"
    def ray(dx, dy, n=16):
        cx, cy = int(round(w["cx"])), int(round(w["cy"]))
        x = (w["x1"] - 1 if dx > 0 else w["x0"]) if dx else cx
        y = (w["y1"] - 1 if dy > 0 else w["y0"]) if dy else cy
        s = ""
        for s_ in range(1, n + 1):
            xx, yy = x + dx * s_, y + dy * s_
            if not (0 <= xx < Ww and 0 <= yy < Hh): break
            c = _ch[pc[yy, xx]]
            if reg[yy, xx] and is_diff(rcls[reg[yy, xx]]): c = c.upper() if c in "np" else "D"
            s += c
        return s
    def pr(dx, dy):
        r, dist = probe(w, dx, dy)
        return [r if isinstance(r, (int, str)) or r is None else str(r), dist,
                int(area[r - 1]) if isinstance(r, int) else 0, rcls[r] if isinstance(r, int) else ""]
    return dict(id=w["id"], type=w["type"], cx=w["cx"], cy=w["cy"], x0=int(w["x0"]), y0=int(w["y0"]), x1=int(w["x1"]),
                y1=int(w["y1"]), area=w["area"], ring=round(w["ring"], 2), metal=w.get("metal", 0),
                msides=w.get("metal_sides", 0), up=pr(0, -1), dn=pr(0, 1), lf=pr(-1, 0), rt=pr(1, 0),
                cp=[int(r) for r in contact_probe(w)],
                ru=ray(0, -1), rd=ray(0, 1), rl=ray(-1, 0), rr=ray(1, 0))
def sd_behind(w, dx, dy, min_area):
    """first diffusion region of >= min_area px behind the opening's edge (2 of 3 parallel rays
    agree); smaller pieces (the frame's bright rim) are looked past, field ends the ray"""
    hits = Counter(); dist = defaultdict(list)
    for off in (-1, 0, 1):
        if dx:
            x = w["x1"] - 1 if dx > 0 else w["x0"]; y = int(round(w["cy"])) + off
        else:
            y = w["y1"] - 1 if dy > 0 else w["y0"]; x = int(round(w["cx"])) + off
        for s_ in range(1, P["probe_max"] + 1):
            xx, yy = x + dx * s_, y + dy * s_
            if not (0 <= xx < Ww and 0 <= yy < Hh): break
            r = reg[yy, xx]
            if r and is_diff(rcls[r]):
                if area[r - 1] >= min_area:
                    hits[int(r)] += 1; dist[int(r)].append(s_); break
                continue
            if pc[yy, xx] == 1: break
    if not hits: return (None, None)
    best, cnt = hits.most_common(1)[0]
    return (best, float(np.mean(dist[best]))) if cnt >= 2 else (None, None)

def eared_gate(w):
    """A gate window wider than its stripe: its frame reaches past the stripe's edges over the
    field (two small framed "ears" beside the channel). With a 7 px channel the opening is as thick
    as the thinnest contacts and was read as one: the gate line then shorted the source to the drain
    and to itself. Signs: 7 px across the short axis, two different pieces of one diffusion type right
    behind the frame on the short-axis sides, no diffusion within eared_sd_max px on the long-axis
    sides (the ears). Returns (orient, source, drain) or None."""
    wd, ht = w["x1"] - w["x0"], w["y1"] - w["y0"]
    if min(wd, ht) > P["contact_min_thick"]:
        return None
    ma, sm = P["eared_min_area"], P["eared_sd_max"]
    sides = (((0, -1), (0, 1)), ((-1, 0), (1, 0)))
    for o, (sd_dirs, ear_dirs) in (("v", sides), ("h", sides[::-1])):
        along = ht if o == "v" else wd
        across = wd if o == "v" else ht
        if along > P["contact_min_thick"] or across < along:
            continue
        (a, da), (b, db) = sd_behind(w, *sd_dirs[0], ma), sd_behind(w, *sd_dirs[1], ma)
        if a is None or b is None or a == b or rcls[a] != rcls[b] or da > sm or db > sm:
            continue
        ears = [sd_behind(w, *e, ma) for e in ear_dirs]
        if any(r is not None and dd_ <= sm for r, dd_ in ears):
            continue
        return (o, a, b)
    return None

_clog = []
n_eared = 0; n_shift = 0; n_pcont = 0
win_by_region = {w["region"]: w for w in windows if w.get("region")}
failed_gates = []
transistors, contacts, problems = [], [], []
for r in mixed:
    sl = objs[r - 1]
    problems.append(f"diffusion region {r} near ({(sl[1].start+sl[1].stop)//2},{(sl[0].start+sl[0].stop)//2}) mixes n and p colours")
n_bar = Counter()
for w in windows:
    g = metal_at(w)
    w["metal"] = g
    if w["type"] == "bar":
        horiz_bar = (w["x1"] - w["x0"]) >= (w["y1"] - w["y0"])
        sdirs = ((0, -1), (0, 1)) if horiz_bar else ((-1, 0), (1, 0))
        (s1, sd1), (s2, sd2) = probe(w, *sdirs[0]), probe(w, *sdirs[1])
        e1, e2 = (probe(w, -1, 0)[0], probe(w, 1, 0)[0]) if horiz_bar else (probe(w, 0, -1)[0], probe(w, 0, 1)[0])
        thin = min(w["x1"] - w["x0"], w["y1"] - w["y0"]) <= P["gate_max_thick"]
        # a source / drain on a long side must start right behind the frame and be more than
        # the 1-2 px rim of the stripe the opening lies in: a long opening ALONG a narrow
        # stripe (the long-channel loads of the ROM columns and PLA rows) has only such rims
        # (or another region beyond the stripe's edge) on its long sides
        side_sd = (isinstance(s1, int) and isinstance(s2, int) and s1 != s2 and
                   (P["bar_sd_depth"] <= 0 or
                    (sd1 <= P["bar_sd_gap"] and sd2 <= P["bar_sd_gap"] and
                     sd_depth(w, *sdirs[0], s1) >= P["bar_sd_depth"] and sd_depth(w, *sdirs[1], s2) >= P["bar_sd_depth"])))
        if os.environ.get("EXTRACT_BARLOG"):
            print("barlog", round(w["cx"]), round(w["cy"]), w["x1"] - w["x0"], w["y1"] - w["y0"], s1, sd1, s2, sd2,
                  sd_depth(w, *sdirs[0], s1) if isinstance(s1, int) else -1, sd_depth(w, *sdirs[1], s2) if isinstance(s2, int) else -1,
                  e1, e2, int(thin), "old_side" if (isinstance(s1, int) and isinstance(s2, int) and s1 != s2) else "-", "new_side" if side_sd else "-")
        if side_sd:
            w["type"] = "gate"; w["force_orient"] = "v" if horiz_bar else "h"
        elif thin and isinstance(e1, int) and isinstance(e2, int) and e1 != e2:
            # a long-channel transistor: the thin window's ends face its source and drain
            w["type"] = "gate"; w["force_orient"] = "h" if horiz_bar else "v"
        elif w["area"] > 500:
            w["type"] = "drop"          # a long pale stripe that is no gate: not a contact either
        elif P["bar_cp_sides"] and w["area"] >= P["bar_contact_min_area"] and                 (lambda a_, b_: bool(a_) and bool(b_) and a_[0] != b_[0] and rcls[a_[0]] == rcls[b_[0]])(
                    side_regions(w, *sdirs[0]), side_regions(w, *sdirs[1])):
            # the long sides' probes stopped at a field-coloured pixel in the frame, but the contact
            # rays reach two different pieces of one type on the two long sides: a strip of gate oxide
            # under its gate line (RAM bottom periphery: the right part of the gate row, e.g. (2681,2830),
            # read as a contact, put the gate on its own source and drain and merged net 16)
            a_, b_ = side_regions(w, *sdirs[0])[0], side_regions(w, *sdirs[1])[0]
            w["type"] = "gate"; w["force_orient"] = "v" if horiz_bar else "h"; w["sd_pair"] = (a_, b_)
            w["bar_cp"] = True
        elif w["area"] < P["bar_contact_min_area"]:
            # a bright speck inside a gate's frame (the rest of the opening reads dark): real
            # contacts are >= 7 px thick. As a "contact" it shorted the gate line to the stripe.
            # Look past the frame's rim slivers for the source / drain on the long sides.
            (a_, da_), (b_, db_) = (sd_behind(w, *sdirs[0], P["eared_min_area"]),
                                    sd_behind(w, *sdirs[1], P["eared_min_area"]))
            if (a_ is not None and b_ is not None and a_ != b_ and rcls[a_] == rcls[b_]
                    and max(da_, db_) <= P["bar_sd_reach"]):
                w["type"] = "gate"; w["force_orient"] = "v" if horiz_bar else "h"; w["sd_pair"] = (a_, b_)
            else:
                w["type"] = "drop"
        else:
            w["type"] = "contact"
        n_bar[w["type"] + ("/cp" if w.get("bar_cp") else "")] += 1
        if w["type"] == "drop": continue
    if os.environ.get("EXTRACT_CONTLOG"):
        _clog.append(window_features(w))
    if w["type"] == "contact" and P["eared_sd_max"] > 0 and not w.get("manual"):
        _eg = eared_gate(w)
        if _eg:
            w["type"] = "gate"; w["force_orient"] = _eg[0]; w["sd_pair"] = (_eg[1], _eg[2]); n_eared += 1
    if w["type"] == "contact":
        # diffusion right behind the contact's oxide ring, in any of the 4 directions
        dregs = contact_probe(w)
        if not dregs:
            problems.append(f"contact #{w['id']} at ({w['cx']:.0f},{w['cy']:.0f}): no diffusion around it")
        if not g:
            problems.append(f"contact #{w['id']} at ({w['cx']:.0f},{w['cy']:.0f}): no metal over it")
        for r in dregs:
            union(("D", r), ("M", g) if g else ("D", dregs[0]))
        if g and not dregs:
            find(("M", g))
        contacts.append(dict(id=w["id"], x=w["cx"], y=w["cy"], metal=g, diff=dregs, **({"pad": True} if w.get("pad") else {})))
    else:
        fx = next((o for o in OV.get("fix_gates", []) if abs(o["x"] - w["cx"]) <= 4 and abs(o["y"] - w["cy"]) <= 4), None)
        if fx:
            # manual correction: source / drain given by points
            ks, kd = key_at(*fx["s"]), key_at(*fx["d"])
            if ks and kd:
                ttype = ttype_of(w, ks, kd)
                find(ks); find(kd)
                if g: find(("M", g))
                transistors.append(dict(id=w["id"], x=w["cx"], y=w["cy"], type=ttype, orient=fx.get("orient", "?"),
                                        g=("M", g) if g else None, s=ks, d=kd))
                continue
            problems.append(f"fix_gates at ({fx['x']},{fx['y']}): terminal not found")
        (up, du), (dn, dd_) = probe(w, 0, -1), probe(w, 0, 1)
        (lf, dl), (rt, dr) = probe(w, -1, 0), probe(w, 1, 0)
        vert = isinstance(up, int) and isinstance(dn, int) and up != dn
        horz = isinstance(lf, int) and isinstance(rt, int) and lf != rt
        if w.get("tiny") and (vert and horz or not P["tiny_one_pair"]):
            # source / drain across the short side of the opening (a gate cuts across its stripe).
            # Only a tie-break: a tiny opening under a line crossing a thin stripe is wider than tall
            # (line width x stripe height) while its source / drain lie left / right - when only one
            # axis has two distinct diffusion pieces, that axis is taken (tiny_one_pair=1)
            if (w["x1"] - w["x0"]) < (w["y1"] - w["y0"]): vert = False
            elif (w["y1"] - w["y0"]) < (w["x1"] - w["x0"]): horz = False
        vert0, horz0 = vert, horz
        if w.get("force_orient") == "v": vert, horz = True, False
        elif w.get("force_orient") == "h": vert, horz = False, True
        if vert and horz:
            # a real source/drain pair is two substantial pieces of diffusion; blobs of the
            # window frame / neighbouring cores are small. Clear size difference decides,
            # otherwise the source/drain sit right behind the window edges (shorter distance)
            av, ah = min(area[up - 1], area[dn - 1]), min(area[lf - 1], area[rt - 1])
            if av >= 3 * ah: horz = False
            elif ah >= 3 * av: vert = False
            elif du + dd_ <= dl + dr: horz = False
            else: vert = False
            w["ambiguous"] = True
        if not vert and not horz and P["probe_shift"] and not w.get("force_orient") and not w.get("tiny"):
            # the source / drain lies off the window's axis: a narrow diffusion tail meets the gate's
            # frame at a corner (the input inverters in the middle of the PLA, e.g. (7675,2253): the
            # tail from the column's contact ends 2 px short of the window centre) and the straight
            # rays pass beside it into the field. Look again with the rays shifted sideways; only
            # when one side has its region and the opposite side saw field (or no agreement), and the other axis gives
            # no pair either.
            for a_, b_, dxy, ax in ((up, dn, (0, -1), "v"), (dn, up, (0, 1), "v"),
                                    (lf, rt, (-1, 0), "h"), (rt, lf, (1, 0), "h")):
                if a_ in ("field", None) and isinstance(b_, int):
                    r_, _ = probe_shifted(w, dxy[0], dxy[1], b_)
                    if r_ is None and P["probe_contact"]:
                        cw_ = probe_contact(w, dxy[0], dxy[1])
                        gm_ = metal_at(cw_) if cw_ is not None else 0
                        if gm_ and gm_ == g:
                            # the "contact" lies under the gate's own line: a bright diffusion tail
                            # (a contact would short gate and drain), leading to the real contact
                            # next to it (lower row of the PLA input inverters)
                            gm_ = 0
                            for w2 in windows:
                                if w2 is cw_ or w2.get("type") != "contact": continue
                                gx_ = max(w2["x0"] - cw_["x1"], cw_["x0"] - w2["x1"])
                                gy_ = max(w2["y0"] - cw_["y1"], cw_["y0"] - w2["y1"])
                                if max(gx_, gy_) <= 8 and min(gx_, gy_) < 0:
                                    m2_ = metal_at(w2)
                                    if m2_ and m2_ != g: gm_ = m2_; break
                        if gm_ and gm_ != g:
                            r_ = ("M", gm_); n_pcont += 1
                    if r_ is not None:
                        if ax == "v":
                            if dxy[1] < 0: up = r_
                            else: dn = r_
                            vert = True
                        else:
                            if dxy[0] < 0: lf = r_
                            else: rt = r_
                            horz = True
                        w["shifted"] = True; n_shift += 0 if isinstance(r_, tuple) else 1
                        break
        if vert:
            s, dd, orient = up, dn, "v"
        elif horz:
            s, dd, orient = lf, rt, "h"
        else:
            problems.append(f"gate #{w['id']} at ({w['cx']:.0f},{w['cy']:.0f}): no diffusion pair (up={up} dn={dn} lf={lf} rt={rt})")
            failed_gates.append([round(w["cx"], 1), round(w["cy"], 1), w["x0"], w["y0"], w["x1"], w["y1"],
                                 [v if isinstance(v, (int, str)) or v is None else str(v) for v in (up, dn, lf, rt)], g or 0])
            continue
        if w.get("sd_pair"):
            s, dd = w["sd_pair"]      # an eared gate: the pieces found past the frame's rim slivers
        # the other orientation, when it also has two distinct diffusion pieces (decided globally later)
        alt = [lf, rt] if (orient == "v" and horz0) else ([up, dn] if (orient == "h" and vert0) else None)
        if not g:
            problems.append(f"gate #{w['id']} at ({w['cx']:.0f},{w['cy']:.0f}): no metal over gate")
        ks_ = s if isinstance(s, tuple) else ("D", s); kd_ = dd if isinstance(dd, tuple) else ("D", dd)
        ttype = ttype_of(w, ks_, kd_)
        find(ks_); find(kd_)
        if g: find(("M", g))
        transistors.append(dict(id=w["id"], x=w["cx"], y=w["cy"], type=ttype, orient=orient, g=("M", g) if g else None,
                                s=ks_, d=kd_, alt=alt, tiny=bool(w.get("tiny")), shifted=bool(w.get("shifted"))))

if os.environ.get("EXTRACT_CONTLOG"):
    with open(os.path.join(d, "dbg_windows.jsonl"), "w") as _f:
        for _r in _clog: _f.write(json.dumps(_r) + "\n")

# every diffusion region and metal component is a (possibly trivial) net
for i in range(1, nreg + 1):
    if is_diff(rcls[i]): find(("D", i))
for j in range(1, nm_reg + 1): find(("M", j))

for a_, b_, _, _ in ghost_unions: union(("D", a_), ("D", b_))
problems.append(f"info: {len(ghost_unions)} metal-ghost gaps bridged, {n_ghost} ghost patches given to their stripe")
problems.append(f"info: {n_stripe} stripe-like 'contacts' returned to the diffusion; bars -> {dict(n_bar)}")
if n_pad: problems.append(f"info: {n_pad} contact pads with a dark cut added")
if n_ow: problems.append(f"info: {n_ow} outline-only diffusion wires added")
if n_tiny: problems.append(f"info: {n_tiny} tiny gate openings added")
if n_shift: problems.append(f"info: {n_shift} gates found with sideways-shifted probes")
if n_pcont: problems.append(f"info: {n_pcont} gates with a source / drain under a contact")
if cand_out: problems.append(f"info: {len(cand_out)} one-side line bridges left to egraph as candidates")
if n_uncov: problems.append(f"info: {n_uncov} openings with no metal over them returned to the diffusion")
if n_eared: problems.append(f"info: {n_eared} 7 px 'contacts' with ears beside a stripe read as gates")
if n_ghost_px: problems.append(f"info: metal-ghost gaps in the diffusion bridged: {n_ghost_px} px")
# manual joins: [layer1, x1, y1, layer2, x2, y2]
for l1, x1, y1, l2, x2, y2 in OV.get("joins", []):
    a, b = key_at(l1, x1, y1), key_at(l2, x2, y2)
    if a and b: union(a, b)
    else: problems.append(f"join {l1}({x1},{y1})-{l2}({x2},{y2}): nothing there")

roots = sorted({find(k) for k in list(parent)}, key=str)
net_id = {r: n for n, r in enumerate(roots)}
NET = lambda k: net_id[find(k)] if k else None
net_name = {}
for nname, pts in OV.get("names", {}).items():
    for l, x, y in pts:
        k = key_at(l, x, y)
        if k: net_name[NET(k)] = nname
        else: problems.append(f"name {nname} at {l}({x},{y}): nothing there")
members = defaultdict(list)
for k in list(parent): members[NET(k)].append(k)

# nets touching the crop border are ports
mobjs = ndi.find_objects(mreg)
def border(k):
    sl = (objs if k[0] == "D" else mobjs)[k[1] - 1]
    return sl is not None and (sl[0].start == 0 or sl[1].start == 0 or sl[0].stop == Hh or sl[1].stop == Ww)

tr_out = []
for t in transistors:
    tr_out.append(dict(id=t["id"], x=round(t["x"], 1), y=round(t["y"], 1), type=t["type"], orient=t["orient"],
                       g=NET(t["g"]), s=NET(t["s"]), d=NET(t["d"]),
                       el=[list(t[k]) if t[k] else None for k in ("g", "s", "d")],
                       alt=[["D", int(v)] for v in t["alt"]] if t.get("alt") else None))
    if t.get("tiny"): tr_out[-1]["tiny"] = True
    if t.get("shifted"): tr_out[-1]["shifted"] = True
used = set()
for t in tr_out: used |= {t["g"], t["s"], t["d"]}
nets = {}
for n, ks in members.items():
    ds = [k for k in ks if k[0] == "D"]; ms = [k for k in ks if k[0] == "M"]
    if n not in used and not any(True for c in contacts if c["metal"] and NET(("M", c["metal"])) == n):
        continue
    nets[n] = dict(diff=[int(k[1]) for k in ds], metal=[int(k[1]) for k in ms],
                   dtypes=sorted({rcls[k[1]] for k in ds}), port=any(border(k) for k in ks),
                   area=int(sum(area[k[1] - 1] for k in ds)), name=net_name.get(n))
# net of every diffusion region / metal component (also unused ones: needed to stitch tiles)
dnet_arr = np.full(nreg + 1, -1, np.int32); mnet_arr = np.full(nm_reg + 1, -1, np.int32)
for i in range(1, nreg + 1):
    if ("D", i) in parent: dnet_arr[i] = NET(("D", i))
for j in range(1, nm_reg + 1):
    mnet_arr[j] = NET(("M", j))
np.savez_compressed(os.path.join(d, "labels.npz"), reg=reg.astype(np.int32), mreg=mreg.astype(np.int32), pc=pc, well=well,
                    dnet=dnet_arr, mnet=mnet_arr)
json.dump(dict(params=P, windows=windows, transistors=tr_out, contacts=contacts, nets={str(k): v for k, v in nets.items()},
               problems=problems, failed_gates=failed_gates, ghost=[[int(a), int(b), round(x, 1), round(y, 1)] for a, b, x, y in ghost_unions],
               cand=cand_out), open(os.path.join(d, "netlist.json"), "w"), indent=1, default=int)

# ---------------------------------------------------------------- report + overlays
with open(os.path.join(d, "report.txt"), "w", encoding="utf-8") as f:
    f.write(f"windows {len(windows)}  contacts {len(contacts)}  transistors {len(tr_out)} "
            f"(n {sum(t['type']=='n' for t in tr_out)}, p {sum(t['type']=='p' for t in tr_out)}, ? {sum(t['type']=='?' for t in tr_out)})\n")
    f.write(f"nets used {len(nets)}  ports {sum(v['port'] for v in nets.values())}\n")
    f.write("problems:\n" + "\n".join(problems) + "\n")
print(open(os.path.join(d, "report.txt"), encoding="utf-8").read())

if not P["overlays"]:
    sys.exit(0)
# colour every net
rng = np.random.default_rng(7)
pal = {n: tuple(int(c) for c in rng.integers(60, 255, 3)) for n in nets}
ov = (nm.astype(np.float32) * 0.45).astype(np.uint8)
for n, v in nets.items():
    col = np.array(pal[n], np.uint8)
    for r in v["diff"]:
        ov[reg == r] = col
mo = np.zeros_like(nm)
for n, v in nets.items():
    for j in v["metal"]:
        mo[mreg == j] = pal[n]
K = 2
big = cv2.resize(ov, None, fx=K, fy=K, interpolation=cv2.INTER_NEAREST)
bigm = cv2.resize(mo, None, fx=K, fy=K, interpolation=cv2.INTER_NEAREST)
# metal drawn as outlines in net colour
for n, v in nets.items():
    msk = np.isin(mreg, v["metal"]).astype(np.uint8)
    if not msk.any(): continue
    cnts, _ = cv2.findContours(cv2.resize(msk, None, fx=K, fy=K, interpolation=cv2.INTER_NEAREST), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(big, cnts, -1, pal[n], 1)
for t in tr_out:
    c = (0, 0, 255) if t["type"] == "n" else (255, 80, 0) if t["type"] == "p" else (0, 255, 255)
    cv2.circle(big, (int(K * t["x"]), int(K * t["y"])), 6, c, 2)
for c in contacts:
    cv2.rectangle(big, (int(K * c["x"]) - 5, int(K * c["y"]) - 5), (int(K * c["x"]) + 5, int(K * c["y"]) + 5), (255, 255, 255), 1)
cv2.imwrite(os.path.join(d, "overlay_nets.png"), big)
cv2.imwrite(os.path.join(d, "overlay_metalnets.png"), bigm)
pc_col = np.array([(50, 20, 20), (190, 140, 190), (60, 200, 160), (255, 255, 255), (230, 190, 40), (0, 140, 255)], np.uint8)
cls = pc_col[pc]
cls[win_core] = (0, 0, 255)
cv2.imwrite(os.path.join(d, "regions.png"), cls)
