"""gpath.py <work> A B [A2 B2 ...] : shortest chain of pieces between two egraph nodes (keys like
RAM:BL12, t2_3:M:12, t2_4:D:453), with the edge kind and place of every hop"""
import sys, os, re, json, pickle
from collections import defaultdict, deque
import numpy as np
work = sys.argv[1]
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "..", "..", "..", "x"), "r") if False else None
D = pickle.load(open(os.path.join(work, "egraph.pkl"), "rb"))
KINDS = eval(re.search(r"^KINDS\s*=\s*(\[.*?\]|\(.*?\))", open(sys.argv[-1] if sys.argv[-1].endswith(".py") else r"D:/kb1013vk1-2/tools/egraph.py", encoding="utf-8").read(), re.M | re.S).group(1))
key = D["key"]; E = D["E"]
idx = {k: i for i, k in enumerate(key)}
def parse(s):
    p = s.split(":")
    return (p[0], p[1]) if len(p) == 2 else (p[0], p[1], int(p[2]))
adj = defaultdict(list)
for ei, e in enumerate(E):
    u, v = int(e[0]), int(e[1]); adj[u].append((v, ei)); adj[v].append((u, ei))
args = [a for a in sys.argv[2:] if not a.endswith(".py")]
for a, b in zip(args[::2], args[1::2]):
    s, t = idx[parse(a)], idx[parse(b)]
    prev = {s: None}; dq = deque([s])
    while dq:
        u = dq.popleft()
        if u == t: break
        for v, ei in adj[u]:
            if v not in prev: prev[v] = (u, ei); dq.append(v)
    if t not in prev: print(a, b, "not connected"); continue
    chain = []; u = t
    while prev[u]: pu, ei = prev[u]; chain.append((pu, u, ei)); u = pu
    print(f"== {a} -> {b}: {len(chain)} hops")
    for pu, u, ei in reversed(chain):
        e = E[ei]
        print(f"  {KINDS[int(e[2])]:8s} ({e[3]:.0f},{e[4]:.0f})  {key[pu]} -> {key[u]}")
