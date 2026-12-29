"""netinfo.py <work> net [net ...] : terminals and extent of chip nets"""
import sys, os, json
from collections import Counter
work = sys.argv[1]; nets = [int(a) for a in sys.argv[2:]]
nl = json.load(open(os.path.join(work, "chip_netlist.json")))
for n in nets:
    c = Counter(); xs = []; ys = []
    for t in nl["transistors"]:
        for k in ("g", "s", "d"):
            if t[k] == n:
                c[(t["type"], "g" if k == "g" else "sd", "R" if t["tile"] == "RAM" else "x")] += 1
                xs.append(t["x"]); ys.append(t["y"])
    nm = nl["nets"].get(str(n), {}).get("name")
    print(f"net {n} {nm or ''}: " + " ".join(f"{a}{b}{'(ram)' if r == 'R' else ''}:{v}" for (a, b, r), v in sorted(c.items()))
          + (f"  x {min(xs):.0f}..{max(xs):.0f} y {min(ys):.0f}..{max(ys):.0f}" if xs else ""))
