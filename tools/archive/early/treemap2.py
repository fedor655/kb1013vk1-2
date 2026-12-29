# General tree model: 5 levels, root splits j0-15 | j16-29(+2 missing). Anchors via argv "p:j,...".
import itertools, json, sys
S1 = {0, 3, 4, 7, 8, 11, 12, 15, 17, 20, 22, 25, 26, 29}
LEFT = [(2 * m, 2 * m + 1) for m in range(8)]
RIGHT = [(16, None), (17, 18), (19, 20), (21, None), (22, 23), (24, 25), (26, 27), (28, 29)]
anchors = {int(a): int(b) for a, b in (kv.split(":") for kv in sys.argv[2].split(","))} if len(sys.argv) > 2 and sys.argv[2] else {}
def leafsel(node, b1, s1val):
    a, c = node
    if c is None:
        return a                              # single chain: no level-1 select, passes for both values
    s1 = a if a in S1 else c
    s2 = c if s1 == a else a
    return s1 if b1 == s1val else s2
def half_maps(order4, nodes, pages, s1val):
    """yield (polarity tuple, {page: chain or None})"""
    for pol in itertools.product((0, 1), repeat=7):
        m = {}
        for p in pages:
            bits = [(p >> order4[L]) & 1 for L in range(4)]
            i4 = 0 if bits[3] == pol[6] else 1
            i3 = 2 * i4 + (0 if bits[2] == pol[4 + i4] else 1)
            i2 = 2 * i3 + (0 if bits[1] == pol[i3] else 1)
            m[p] = leafsel(nodes[i2], bits[0], s1val)
        yield pol, m
out = []
for root in range(5):
    for rpol in (0, 1):          # root bit value that selects the LEFT half
        left_pages = [p for p in range(32) if ((p >> root) & 1) == rpol]
        right_pages = [p for p in range(32) if ((p >> root) & 1) != rpol]
        if any(p > 28 for p in left_pages): continue        # missing pages must be on the right
        rest = [b for b in range(5) if b != root]
        for order4 in itertools.permutations(rest):
            for s1val in (0, 1):
                L = []
                for pol, m in half_maps(order4, LEFT, left_pages, s1val):
                    if all(m.get(p) == j for p, j in anchors.items() if p in m): L.append(m)
                if not L: continue
                R = []
                for pol, m in half_maps(order4, RIGHT, right_pages, s1val):
                    real = [m[p] for p in right_pages if p <= 28]
                    ok = 16 not in real and len(set(real)) == len(real)
                    ok = ok and sorted(m[p] for p in right_pages if p > 28) == [16, 16, 21]
                    if ok and all(m.get(p) == j for p, j in anchors.items() if p in m): R.append(m)
                for ml in L:
                    for mr in R:
                        mm = dict(ml); mm.update({p: j for p, j in mr.items() if p <= 28})
                        if sorted(mm.values()) == sorted(set(range(30)) - {16}):
                            out.append(((root, rpol, order4, s1val), mm))
uniq = {}
for cfg, mm in out:
    uniq.setdefault(tuple(mm[p] for p in range(29)), cfg)
print("solutions", len(out), "distinct", len(uniq))
from collections import Counter
print("configs (root, rootpol, order, s1val):", Counter((c[0], c[2], c[3]) for c in uniq.values()).most_common(12))
json.dump([list(k) for k in uniq], open(sys.argv[1], "w"))
for k in list(uniq)[:6]: print(uniq[k], " ".join(f"{p}:{k[p]}" for p in range(29)))
