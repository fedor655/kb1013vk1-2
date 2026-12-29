"""netwhy.py <snap.npz> <netlist> net [net...] [cyc=0..N]
For each net: its value per snapshot sub-phase (majority over the chosen cycles, with the 0/1/X counts), and every
transistor with a source/drain on it: type, position, gate net and its value, the other side's net and value."""
import sys, json, collections
import numpy as np
a = sys.argv[1:]
opt = dict(x.split("=", 1) for x in a[2:] if "=" in x)
want = [int(x) for x in a[2:] if "=" not in x]
z = np.load(a[0])
snaps, nets, ph = z["snaps"], z["nets"], z["snapph"]
col = {int(n): i for i, n in enumerate(nets)}
c0, c1 = (int(v) for v in opt.get("cyc", f"0..{snaps.shape[0]}").split(".."))
S = snaps[c0:c1]
nl = json.load(open(a[1]))
names = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}


def val(n):
    if n not in col: return "  (not in snap)"
    s = S[:, :, col[n]]
    out = []
    for j in range(s.shape[1]):
        c = collections.Counter(s[:, j].tolist())
        v, k = c.most_common(1)[0]
        tag = {0: "0", 1: "1"}.get(int(v), "X")
        out.append(tag if k == s.shape[0] else tag.lower() + f"({k * 100 // s.shape[0]}%)")
    return " ".join(out)


def nm(n):
    return f"{n}({names[n]})" if n in names else str(n)


for n in want:
    print(f"net {nm(n)}: sub-phases {[int(j) + 1 for j in ph]}: {val(n)}")
    for t in nl["transistors"]:
        for k, o in (("s", "d"), ("d", "s")):
            if t[k] == n:
                print(f"   {t['type']} ({t['x']},{t['y']}) g={nm(t['g'])}: {val(t['g'])}   other {o}={nm(t[o])}: {val(t[o])}")
        if t["g"] == n and t["s"] != n and t["d"] != n:
            pass
    ng = sum(t["g"] == n for t in nl["transistors"])
    print(f"   (gate of {ng} transistors)")
