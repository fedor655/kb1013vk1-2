"""setcut2.py <work> NET boxA boxB : like setcut.py, plus the pieces of each side with global bboxes and
the S/D terminals on each side."""
import sys, os, json
import numpy as np, networkx as nx
sys.path.insert(0, r"D:/kb1013vk1-2/tools")
import egraph
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "setcut.py"), encoding="utf-8").read().split("# what each side holds")[0])
def bbox(k):
    tid, L, lab = k
    t = tiles[tid]
    if tid not in sub: sub[tid] = np.load(os.path.join(work, "tiles", tid, "sub.npz"))
    arr = sub[tid]["sreg"] if L == "D" else sub[tid]["smreg"]
    ys, xs = np.nonzero(arr == lab)
    if len(xs) == 0: return None
    return (int(xs.min() + t["ox"]), int(ys.min() + t["oy"]), int(xs.max() + t["ox"]), int(ys.max() + t["oy"]), len(xs))
for nm_, S_ in (("A", Sset), ("B", Tset)):
    print("== side", nm_)
    for x in sorted((x for x in S_ if x not in ("SRC", "SNK")), key=lambda i: str(D["key"][i])):
        k = D["key"][x]
        if not isinstance(k, tuple): print("   ", k); continue
        print("   ", k, bbox(k))
    for t in nl["transistors"]:
        for kk in ("s", "d"):
            if t[kk] == net:
                p = piece_at(t["tile"], t["x"], t["y"])
                if p in S_: print("    term", t["type"], t["x"], t["y"], "g", t["g"])
