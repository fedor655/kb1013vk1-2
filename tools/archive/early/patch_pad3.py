import sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (s.count(a), a[:90])
    s = s.replace(a, b)
rep('KINDS = ["contact", "ghost", "stitch", "join", "rom", "mline", "ram", "cap"]',
    'KINDS = ["contact", "ghost", "stitch", "join", "rom", "mline", "ram", "cap", "pad"]')
rep('''        for co in tn["contacts"]:
            ds = co["diff"]; lx, ly = co["x"], co["y"]
            if co["metal"]:
                mk = sub_at("M", co["metal"], lx, ly, 8)
                if mk is None: continue          # outside this tile's window: the neighbour has it
                for r in ds:
                    dk = sub_at("D", r, lx, ly, 18)
                    if dk: g.edge(mk, dk, 0, lx + ox, ly + oy)
            else:
                dks = [k_ for k_ in (sub_at("D", r, lx, ly, 18) for r in ds) if k_]
                for k_ in dks[1:]: g.edge(dks[0], k_, 0, lx + ox, ly + oy)''',
'''        for co in tn["contacts"]:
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
                for k_ in dks[1:]: g.edge(dks[0], k_, ck, lx + ox, ly + oy)''')
rep('''        if ram_inside is not None and kd in (0, 1, 5) and ram_inside(x, y):''',
    '''        if ram_inside is not None and kd in (0, 1, 5, 8) and ram_inside(x, y):''')
rep('''        if rom_frame is not None and kd in (0, 1, 5, 7) and rom_frame.inside(x, y):''',
    '''        if rom_frame is not None and kd in (0, 1, 5, 7, 8) and rom_frame.inside(x, y):''')
rep('''    accept_candidates(D)
    nsw = fix_orientation(D)''', '''    if G_.get("repair_shorts", True):
        cut_rim_slivers(D, work, tiles)     # before the conditional links: a sliver joins two pads
    accept_candidates(D)
    nsw = fix_orientation(D)''')
rep('''        if KINDS[int(E[a, 2])] != "contact" or KINDS[int(E[b, 2])] != "contact": return False''',
    '''        if KINDS[int(E[a, 2])] not in ("contact", "pad") or KINDS[int(E[b, 2])] not in ("contact", "pad"): return False''')
rep('''        if KINDS[k] == "contact" and (sliver(u) or sliver(v)): return 3''',
    '''        if KINDS[k] in ("contact", "pad") and (sliver(u) or sliver(v)): return 3''')
# new function: pass 0 alone, before the candidates
rep('''def repair_shorts(D, work, tiles, rounds=3, sliver_area=100, rim_dist=(20, 30)):''',
'''def cut_rim_slivers(D, work, tiles, sliver_area=100, rim_dist=(20, 30)):
    """Pass 0 of repair_shorts, run before the conditional links are judged: a small diffusion piece
    without terminals whose only two links are contacts (plain or on pads) 20-29 px apart to two
    different metal pieces is the bright halo between their dark frames (the lens between two
    neighbouring pads of a column). Left in place it joined the pads' lines while they were judged."""
    ar = piece_areas(work, tiles)
    w = terminal_weights(D)
    E = D["E"]; key = D["key"]
    inc = defaultdict(list)
    for i in range(len(E)):
        if not D["removed"][i]:
            inc[int(E[i, 0])].append(i); inc[int(E[i, 1])].append(i)
    ck = (KINDS.index("contact"), KINDS.index("pad"))
    n_rim = 0
    for n in range(len(key)):
        kk = key[n]
        if not (isinstance(kk, tuple) and len(kk) == 3 and kk[1] == "D"): continue
        if ar.get(kk, 10 ** 9) > sliver_area or w[n] != [0, 0, 0] or len(inc[n]) != 2: continue
        a, b = inc[n]
        if int(E[a, 2]) not in ck or int(E[b, 2]) not in ck: continue
        ma = int(E[a, 0]) if int(E[a, 1]) == n else int(E[a, 1])
        mb = int(E[b, 0]) if int(E[b, 1]) == n else int(E[b, 1])
        dd = float(np.hypot(E[a, 3] - E[b, 3], E[a, 4] - E[b, 4]))
        if ma == mb or not (rim_dist[0] <= dd < rim_dist[1]): continue
        D["removed"][a] = D["removed"][b] = True
        n_rim += 1
        D["problems"].append(f"info: contact-rim sliver cut: {kk} between contacts "
                             f"({E[a, 3]:.0f},{E[a, 4]:.0f}) and ({E[b, 3]:.0f},{E[b, 4]:.0f})")
    print(f"contact-rim slivers cut (before the conditional links): {n_rim}")
    return n_rim


def repair_shorts(D, work, tiles, rounds=3, sliver_area=100, rim_dist=(20, 30)):''')
# accept_candidates: pads first, then caps
i0 = s.index("def accept_candidates(D):")
i1 = s.index("def fix_orientation(D):")
s = s[:i0] + '''def accept_candidates(D):
    """Conditional links, accepted one by one with a union-find over the nets built without them.
    * "pad": contacts on dark-cut pads (extract.py, pad_contacts; 1110 chip-wide). A few are no
      contacts: a grey square between two gates under their gate line, a pad of the VSS line on a
      stripe of VDD. Rejected when the union would join two differently named nets, put a gate on its
      own source/drain, or put a transistor's source and drain on one net.
    * "cap": one-side line bridges; rejected on the same grounds and also when both nets already
      carry sources/drains (or a name): drawn unconditionally, some joined two driven nets.
    Pads go first: they are physical contacts, and the bridges are judged against the nets they make."""
    E = D["E"]; rem = D["removed"]
    kinds = [KINDS.index("pad"), KINDS.index("cap")]
    cand = {k: [i for i in np.nonzero(E[:, 2] == k)[0].tolist() if not rem[i]] for k in kinds}
    if not any(cand.values()): return
    for k in kinds:
        for i in cand[k]: rem[i] = True
    comp = components(D)
    drv = defaultdict(bool); gate_of = defaultdict(set); s_of = defaultdict(set); d_of = defaultdict(set)
    names = defaultdict(set)
    for ti, t in enumerate(D["TR"]):
        if t[4] >= 0: gate_of[int(comp[t[4]])].add(ti)
        if t[5] >= 0: drv[int(comp[t[5]])] = True; s_of[int(comp[t[5]])].add(ti)
        if t[6] >= 0: drv[int(comp[t[6]])] = True; d_of[int(comp[t[6]])].add(ti)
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
            if kn == "cap" and drv[a] and drv[b]: why = "two driven"
            elif names[a] and names[b] and names[a] != names[b]: why = "rail to rail"
            elif (gate_of[a] & (s_of[b] | d_of[b])) or (gate_of[b] & (s_of[a] | d_of[a])): why = "gate on own S/D"
            elif (s_of[a] & d_of[b]) or (s_of[b] & d_of[a]): why = "S==D"
            if why:
                acc[why] += 1
                D["problems"].append(f"info: {kn} link rejected ({why}) at ({E[i, 3]:.0f},{E[i, 4]:.0f})")
                continue
            if len(gate_of[a]) + len(s_of[a]) + len(d_of[a]) > len(gate_of[b]) + len(s_of[b]) + len(d_of[b]): a, b = b, a
            par[a] = b; drv[b] = drv[a] or drv[b]
            gate_of[b] |= gate_of.pop(a, set()); s_of[b] |= s_of.pop(a, set()); d_of[b] |= d_of.pop(a, set())
            names[b] |= names.pop(a, set())
            rem[i] = False; acc["accepted"] += 1
        D["problems"].append(f"info: conditional links ({kn}): {dict(acc)}")
        print(f"{kn} links: {dict(acc)}")


''' + s[i1:]
open(p, "w", encoding="utf-8").write(s)
print("egraph ok")
