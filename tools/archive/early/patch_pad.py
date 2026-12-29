import sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
a = 'cand_min_part=20, type_by="well", overlays=True)'
assert s.count(a) == 1
s = s.replace(a, 'cand_min_part=20, pad_contacts=1, pad_min_area=30, pad_max_area=200, pad_aspect=1.6, pad_fill=0.55, pad_ring=0.95, pad_metal_L=150, type_by="well", overlays=True)')
b = '''windows = [w for w in windows if not _uncovered(w)]
win_core = np.isin(creg, [w["region"] for w in windows])'''
assert s.count(b) == 1
s = s.replace(b, '''windows = [w for w in windows if not _uncovered(w)]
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
win_core = np.isin(creg, [w["region"] for w in windows])''')
c = '''problems.append(f"info: {n_stripe} stripe-like 'contacts' returned to the diffusion; bars -> {dict(n_bar)}")'''
assert s.count(c) == 1
s = s.replace(c, c + '''
if n_pad: problems.append(f"info: {n_pad} contact pads with a dark cut added")''')
open(p, "w", encoding="utf-8").write(s)
print("ok")
