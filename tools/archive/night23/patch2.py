P = "D:/kb1013vk1-2/tools/"
s = open(P + "strips.py", encoding="utf-8").read()
s = s.replace('''    flo, fhi = fieldlike(ilo), fieldlike(ihi); par = parents(lo, hi, len(fhi))
    fhi |= flo[par] & (ihi["viol"] >= .3) & (ihi["olive"] < .1)          # a splinter of a field pocket
''', '''    flo, fhi = fieldlike(ilo), fieldlike(ihi); par = parents(lo, hi, len(fhi))
    flo |= (ilo["A"] > 124) & (ilo["st"][:, 4] > 2500)                   # strips that leaked into the field: look at the stricter map
    fhi |= (ihi["A"] > 125) & (ihi["st"][:, 4] > 2500)
    fhi |= flo[par] & (ihi["viol"] >= .3) & (ihi["olive"] < .1)          # a splinter of a field pocket
''')
s = s.replace('''    leak = ((ilo["A"] > 124) & (ilo["st"][:, 4] > 2500)) | flo; ulo &= ~leak
    uhi &= ~((ihi["A"] > 125) & (ihi["st"][:, 4] > 2500)) & ~fhi
''', '''    leak = flo; ulo &= ~leak; uhi &= ~fhi
''')
s = s.replace('''                if k: g.edge(g.key[t[q]], k, 12, float(t[0]), float(t[1])); n[2] += 1
                continue''', '''                if k:
                    if k not in g.id: SCRAP.add(k)
                    g.edge(g.key[t[q]], k, 12, float(t[0]), float(t[1])); n[2] += 1
                continue''')
s = s.replace('''            t[q] = g.node(k)
    return n
''', '''            SCRAP.discard(k); t[q] = g.node(k)
    return n
''')
s = s.replace('''def fill_terminals(TR,''', '''SCRAP = set()        # strip nodes that only extracted scraps are tied to: no contact openings are looked for there (tie_strip_nodes)


def fill_terminals(TR,''')
s = s.replace('''    """the strips used as terminals: extracted pieces inside them, and contact openings whose frame they touch, are tied to them"""
''', '''    """the strips used as terminals: extracted pieces inside them, and contact openings whose frame they touch, are tied to them
    (contact openings only for strips a device needs because the extraction has nothing there: a strip that merely runs past a
    contact square of another line must not be tied to it)"""
''')
s = s.replace('''                    if n < 2 or v not in ids[k]: continue
''', '''                    if n < 2 or v not in ids[k] or ("STRIP", k, v) in SCRAP: continue
''')
open(P + "strips.py", "w", encoding="utf-8").write(s)
print(s.count("SCRAP"))
