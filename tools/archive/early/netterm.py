"""netterm.py <netlist> net... : every transistor terminal on the nets (type, position, g/s/d, the other nets)."""
import sys, json, collections
nl = json.load(open(sys.argv[1]))
names = {int(k): v.get("name") for k, v in nl["nets"].items() if v.get("name")}
def nm(n): return f"{n}({names[n]})" if n in names else str(n)
use = collections.defaultdict(list)
for t in nl["transistors"]:
    for k in ("g", "s", "d"): use[t[k]].append((k, t))
for a in sys.argv[2:]:
    n = int(a)
    L = use.get(n, [])
    print(f"== net {nm(n)}: {sum(k == 'g' for k, _ in L)} g, {sum(k != 'g' for k, _ in L)} sd")
    for k, t in sorted(L, key=lambda kt: (kt[1]["y"], kt[1]["x"])):
        print(f"   {k:2s} {t['type']} ({t['x']},{t['y']}) g={nm(t['g'])} s={nm(t['s'])} d={nm(t['d'])} src={t.get('src', t.get('kind', ''))}")
