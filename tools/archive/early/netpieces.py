# netpieces.py work NET [N] -- pieces of one global net with the most n / p S/D and gates around them
import sys, os, json, numpy as np
from collections import defaultdict
sys.path.insert(0, r"D:/kb1013vk1-2/tools")
sys.argv_saved = sys.argv; work, net = sys.argv[1], int(sys.argv[2]); N = int(sys.argv[3]) if len(sys.argv) > 3 else 8
import importlib.util
spec = importlib.util.spec_from_file_location("egraph", r"D:/kb1013vk1-2/tools/egraph.py")
eg = importlib.util.module_from_spec(spec); sys.argv = ["egraph", work, "none"]
try: spec.loader.exec_module(eg)
except SystemExit: pass
except KeyError: pass
D = eg.load(work); comp = np.load(os.path.join(work, "egraph_comp.npy"))
gid = {int(k): v for k, v in json.load(open(os.path.join(work, "egraph_gid.json"))).items()}
cid = next(c for c, n in gid.items() if n == net)
nodes = np.nonzero(comp == cid)[0]
w = eg.terminal_weights(D); xy = eg.node_xy(D, work)
tot = [sum(w[n][j] for n in nodes if n in w) for j in range(3)]
print(f"net {net}: {len(nodes)} pieces, n {tot[0]} p {tot[1]} g {tot[2]}")
for j, nm_ in ((0, "n"), (1, "p"), (2, "g")):
    top = sorted([n for n in nodes if n in w], key=lambda n: -w[n][j])[:N]
    print(f"-- most {nm_}:", "; ".join(f"{D['key'][n]} ({xy.get(n, (0, 0))[0]:.0f},{xy.get(n, (0, 0))[1]:.0f}) n{w[n][0]} p{w[n][1]} g{w[n][2]}" for n in top))
