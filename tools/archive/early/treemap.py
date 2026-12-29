# Enumerate page->column maps from the column-mux tree model.
import itertools, json, sys
S1 = {0, 3, 4, 7, 8, 11, 12, 15, 17, 20, 22, 25, 26, 29}
LEFT_PAIRS = [(2 * m, 2 * m + 1) for m in range(8)]
RIGHT_NODES = [(16, None), (17, 18), (19, 20), (21, None), (22, 23), (24, 25), (26, 27), (28, 29)]
def leaf(node, b1):
    a, c = node
    if c is None: return ("single", a)          # selected regardless of b1 (sibling missing)
    s1 = a if a in S1 else c
    s2 = c if s1 == a else a
    return ("pair", s1 if b1 else s2)
def build(order, pol, nodes, base):
    """order: page-bit index for levels 1..4; pol: dict level->list of polarities (bit value that picks LEFT child)"""
    m = {}
    for q in range(16):
        p = base + q
        bits = [(p >> order[L]) & 1 for L in range(4)]
        # level 4: choose half (0..1) of 8 nodes
        i4 = 0 if bits[3] == pol[4][0] else 1
        i3 = 2 * i4 + (0 if bits[2] == pol[3][i4] else 1)
        i2 = 2 * i3 + (0 if bits[1] == pol[2][i3] else 1)
        node = nodes[i2]
        kind, j = leaf(node, bits[0])
        if kind == "single":
            # the missing sibling is selected for one value of b1: assume single sits on the value that makes it reachable
            m.setdefault(("single", j), []).append(p)
        else:
            m[p] = j
    return m
sols = []
for k1 in (0, 1):
    rest = [b for b in range(4) if b != k1]
    for perm in itertools.permutations(rest):
        order = [k1] + list(perm)
        for pl in itertools.product((0, 1), repeat=7):
            polL = {2: pl[0:4], 3: pl[4:6], 4: pl[6:7]}
            mL = build(order, polL, [p for p in LEFT_PAIRS], 0)
            if mL.get(0) != 1 or mL.get(15) != 15: continue
            for pr in itertools.product((0, 1), repeat=7):
                polR = {2: pr[0:4], 3: pr[4:6], 4: pr[6:7]}
                mR = build(order, polR, RIGHT_NODES, 16)
                sing16 = mR.get(("single", 16), []); sing21 = mR.get(("single", 21), [])
                # each single node gets 2 page addresses (both b1 values); one is the real page, the other missing
                if sorted(sing21) not in ([28, 29], [28, 30]): continue
                if not set(sing16) <= {29, 30, 31}: continue
                real = {p: j for p, j in mR.items() if isinstance(p, int)}
                if any(p > 28 for p in real): continue
                if sorted(real) != list(range(16, 28)): continue
                mm = dict(mL); mm.update(real); mm[28] = 21
                sols.append((order, pl, pr, mm))
print("solutions:", len(sols))
uniq = {}
for order, pl, pr, mm in sols:
    key = tuple(mm[p] for p in range(29))
    uniq.setdefault(key, []).append((order, pl, pr))
print("distinct maps:", len(uniq))
for key, v in uniq.items():
    print(v[0][0], "p16->j%d" % key[16], " ".join(f"{p}:{key[p]}" for p in range(29)))
json.dump([list(k) for k in uniq], open(sys.argv[1], "w"))
