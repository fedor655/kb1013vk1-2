"""trat.py <netlist> x,y[,r] ... : the transistors within r (default 3) px of each point with their nets."""
import sys, json
nl = json.load(open(sys.argv[1]))
names = {int(k): v.get("name") for k, v in nl["nets"].items() if v.get("name")}
def nm(n): return f"{n}({names[n]})" if n in names else str(n)
for a in sys.argv[2:]:
    v = [float(q) for q in a.split(",")]; x, y = v[0], v[1]; r = v[2] if len(v) > 2 else 3
    for t in nl["transistors"]:
        if (t["x"] - x) ** 2 + (t["y"] - y) ** 2 <= r * r:
            print(f"({x},{y}): {t['type']} ({t['x']},{t['y']}) g={nm(t['g'])} s={nm(t['s'])} d={nm(t['d'])}")
