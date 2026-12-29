import sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (s.count(a), a[:90])
    s = s.replace(a, b)
rep('''def cut_rim_slivers(D, work, tiles, sliver_area=100, rim_dist=(20, 30)):''',
    '''def cut_rim_slivers(D, work, tiles, sliver_area=100, rim_dist=(20, 30), pad_sliver_area=200):''')
rep('''    neighbouring pads of a column). Left in place it joined the pads' lines while they were judged."""''',
    '''    neighbouring pads of a column). Left in place it joined the pads' lines while they were judged.
    Between two dark-cut pads the halo may take part of their rims too (140 px at (3428,855), it put the
    middle node of an n chain on VDD): up to pad_sliver_area there."""''')
rep('''        if ar.get(kk, 10 ** 9) > sliver_area or w[n] != [0, 0, 0] or len(inc[n]) != 2: continue
        a, b = inc[n]
        if int(E[a, 2]) not in ck or int(E[b, 2]) not in ck: continue''',
    '''        if ar.get(kk, 10 ** 9) > pad_sliver_area or w[n] != [0, 0, 0] or len(inc[n]) != 2: continue
        a, b = inc[n]
        if int(E[a, 2]) not in ck or int(E[b, 2]) not in ck: continue
        both_pads = int(E[a, 2]) == ck[1] and int(E[b, 2]) == ck[1]
        if ar.get(kk, 10 ** 9) > (pad_sliver_area if both_pads else sliver_area): continue''')
# accept_candidates: rail type rule
rep('''    drv = defaultdict(bool); gate_of = defaultdict(set); s_of = defaultdict(set); d_of = defaultdict(set)
    names = defaultdict(set)
    for ti, t in enumerate(D["TR"]):
        if t[4] >= 0: gate_of[int(comp[t[4]])].add(ti)
        if t[5] >= 0: drv[int(comp[t[5]])] = True; s_of[int(comp[t[5]])].add(ti)
        if t[6] >= 0: drv[int(comp[t[6]])] = True; d_of[int(comp[t[6]])].add(ti)''',
'''    drv = defaultdict(bool); gate_of = defaultdict(set); s_of = defaultdict(set); d_of = defaultdict(set)
    names = defaultdict(set); nsd = Counter(); psd = Counter()
    for ti, t in enumerate(D["TR"]):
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
        return False''')
rep('''            elif (s_of[a] & d_of[b]) or (s_of[b] & d_of[a]): why = "S==D"''',
    '''            elif (s_of[a] & d_of[b]) or (s_of[b] & d_of[a]): why = "S==D"
            elif wrong_rail(a, b) or wrong_rail(b, a): why = "wrong rail type"''')
rep('''            names[b] |= names.pop(a, set())
            rem[i] = False; acc["accepted"] += 1''',
    '''            names[b] |= names.pop(a, set()); nsd[b] += nsd.pop(a, 0); psd[b] += psd.pop(a, 0)
            rem[i] = False; acc["accepted"] += 1''')
rep('''      own source/drain, or put a transistor's source and drain on one net.''',
    '''      own source/drain, put a transistor's source and drain on one net, or give VDD a net with more
      n than p sources/drains (VSS: more p than n).''')
open(p, "w", encoding="utf-8").write(s)
print("ok")
