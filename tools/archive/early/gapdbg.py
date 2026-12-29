"""gapdbg.py <work> tile:label ... : why cut_gap_slivers keeps (or cuts) the given diffusion pieces"""
import sys, os
from collections import defaultdict
import numpy as np
sys.path.insert(0, r"D:/kb1013vk1-2/tools")
import egraph
work = sys.argv[1]
D = egraph.load(work); key = D["key"]; E = D["E"]; KINDS = egraph.KINDS
tiles = egraph.tiles_of(work)
ar = egraph.piece_areas(work, tiles); w = egraph.terminal_weights(D)
bbs = egraph.piece_bboxes(work, tiles, "D")
idx = {k: i for i, k in enumerate(key)}
ck = (KINDS.index("contact"), KINDS.index("pad"))
for a in sys.argv[2:]:
    tid, lb = a.split(":"); k = (tid, "D", int(lb)); n = idx[k]
    links = [i for i in range(len(E)) if int(E[i, 0]) == n or int(E[i, 1]) == n]
    print(k, "area", ar.get(k), "w", w[n], "bbox", bbs.get(k))
    for i in links:
        u, v = int(E[i, 0]), int(E[i, 1]); o = v if u == n else u
        print(f"   {KINDS[int(E[i,2])]:8s} ({E[i,3]:.0f},{E[i,4]:.0f}) -> {key[o]} removed={bool(D['removed'][i])}")
