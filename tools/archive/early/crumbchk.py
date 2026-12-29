"""crumbchk.py <work> : every accepted "crumb" link (egraph.pkl): the type of the dangling transistor on the crumb and
the types of the transistors with a source/drain directly on the piece it was tied to (and on that piece's net)."""
import sys, os, pickle, collections
import numpy as np
sys.path.insert(0, r"D:/kb1013vk1-2/tools")
from egraph import components, KINDS
work = sys.argv[1]
D = pickle.load(open(os.path.join(work, "egraph.pkl"), "rb"))
E, rem, key, TR = D["E"], D["removed"], D["key"], D["TR"]
comp = components(D)
on = collections.defaultdict(list); onc = collections.defaultdict(collections.Counter)
for ti, t in enumerate(TR):
    for k in (5, 6):
        if t[k] >= 0:
            on[int(t[k])].append(ti); onc[int(comp[t[k]])][t[2]] += 1
CR = KINDS.index("crumb"); stat = collections.Counter(); rows = []
for i in np.nonzero(E[:, 2] == CR)[0]:
    u, w, x, y = int(E[i, 0]), int(E[i, 1]), E[i, 3], E[i, 4]
    if rem[i]: stat["rejected"] += 1; continue
    tu = collections.Counter(TR[ti][2] for ti in on[u]); tw = collections.Counter(TR[ti][2] for ti in on[w])
    tn = onc[int(comp[w])]
    mine = list(tu)[0] if len(tu) == 1 else "?"
    other = "p" if mine == "n" else "n"
    if tw and other in tw and mine not in tw: v = "piece other type"
    elif tw and other in tw: v = "piece mixed"
    elif tw: v = "piece same type"
    else: v = "piece without S/D"
    stat[v] += 1
    rows.append((v, x, y, mine, dict(tw), dict(tn), key[u], key[w]))
print(dict(stat))
for r in sorted(rows, key=lambda r: (r[0], r[2], r[1])):
    if r[0] != "piece same type": print(f"  {r[0]:18s} ({r[1]:.0f},{r[2]:.0f}) {r[3]}  piece {r[4]}  net {r[5]}  {r[6]} -> {r[7]}")
