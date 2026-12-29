"""rsplit.py <tools> <work> net [k] : minimum cut between the p-rail-like and the n-rail-like
METAL pieces of a net (score = S/D terminals on the piece and its direct neighbours)"""
import sys, os, json
from collections import defaultdict
import numpy as np
sys.path.insert(0, sys.argv[1]); import egraph as eg
import networkx as nx
work, net = sys.argv[2], int(sys.argv[3]); kmin = int(sys.argv[4]) if len(sys.argv) > 4 else 4
D = eg.load(work); comp = np.load(os.path.join(work, "egraph_comp.npy"))
gid = {int(k): v for k, v in json.load(open(os.path.join(work, "egraph_gid.json"))).items()}
cid = next(c for c, n in gid.items() if n == net)
nodes = set(np.nonzero(comp == cid)[0].tolist())
H = eg.nx_graph(D, nodes); w = eg.terminal_weights(D)
nb = defaultdict(set)
for u, v in H.edges(): nb[u].add(v); nb[v].add(u)
sc = {n: [sum(w[m][j] for m in nb[n] | {n}) for j in range(3)] for n in nodes}
isM = lambda n: isinstance(D["key"][n], tuple) and len(D["key"][n]) == 3 and D["key"][n][1] == "M"
P_ = [n for n in nodes if isM(n) and sc[n][1] >= kmin and sc[n][0] == 0]
N_ = [n for n in nodes if isM(n) and sc[n][0] >= kmin and sc[n][1] == 0]
print(f"net {net}: {len(nodes)} pieces; p-rails {len(P_)}, n-rails {len(N_)}")
for n in P_ + N_: H.add_edge("SRC" if n in P_ else n, n if n in P_ else "SNK", capacity=10 ** 9)
val, (S_, T_) = nx.minimum_cut(H, "SRC", "SNK")
print("cut value", val)
cut = [(u, v) for u in S_ for v in H[u] if v in T_ and u != "SRC" and v != "SNK"]
for u, v in sorted(cut, key=lambda e: D["E"][H[e[0]][e[1]]["edges"][0]][3])[:60]:
    for i in H[u][v]["edges"]:
        e = D["E"][i]
        print(f"  {eg.KINDS[int(e[2])]:8s} ({e[3]:.0f},{e[4]:.0f})  {D['key'][u]} - {D['key'][v]}")
ws = [sum(w[n][j] for n in S_ if n != "SRC") for j in range(3)]; wt = [sum(w[n][j] for n in T_ if n != "SNK") for j in range(3)]
print(f"p side: n {ws[0]} p {ws[1]} g {ws[2]};  n side: n {wt[0]} p {wt[1]} g {wt[2]}")
