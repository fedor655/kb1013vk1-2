"""keycut.py <work> "<key a>" "<key b>" : minimum edge cut between two egraph nodes given as Python tuples"""
import sys, os, ast
import numpy as np, networkx as nx
sys.path.insert(0, r"D:/kb1013vk1-2/tools")
import egraph
work = sys.argv[1]; ka, kb = ast.literal_eval(sys.argv[2]), ast.literal_eval(sys.argv[3])
D = egraph.load(work); comp = np.load(os.path.join(work, "egraph_comp.npy"))
kidx = {k: i for i, k in enumerate(D["key"])}
s, t = kidx[ka], kidx[kb]
if comp[s] != comp[t]: sys.exit("different nets")
nodes = set(np.nonzero(comp == comp[s])[0].tolist())
H = egraph.nx_graph(D, nodes)
cut = nx.minimum_edge_cut(H, s, t)
print(f"{len(nodes)} pieces, cut {len(cut)}")
for u, v in cut:
    for i in H[u][v]["edges"]:
        e = D["E"][i]; print(f"  {egraph.KINDS[int(e[2])]:8s} ({e[3]:.0f},{e[4]:.0f}) {D['key'][u]} - {D['key'][v]}")
p = nx.shortest_path(H, s, t)
print("path:")
for a, b in zip(p, p[1:]):
    e = D["E"][H[a][b]["edges"][0]]
    print(f"  {egraph.KINDS[int(e[2])]:8s} ({e[3]:.0f},{e[4]:.0f}) {D['key'][a]} -> {D['key'][b]}")
