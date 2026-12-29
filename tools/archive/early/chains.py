"""chains.py <netlist> [box=x0,y0,x1,y1] [type=p] [min=2]: series chains of transistors (inner nodes with exactly two
S/D terminals and no gate load) inside a box; prints each chain's ends (net, S/D count, gate count, name), its
length, gate nets in order and the x/y span"""
import sys, json, collections
a = sys.argv[1:]; opt = dict(x.split("=", 1) for x in a[1:] if "=" in x)
nl = json.load(open(a[0])); T = nl["transistors"]
names = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}
box = [float(v) for v in opt.get("box", "2350,3300,7150,4760").split(",")]
ty = opt.get("type", "p"); mn = int(opt.get("min", 2))
inb = lambda t: box[0] <= t["x"] <= box[2] and box[1] <= t["y"] <= box[3]
sd = collections.defaultdict(list); gl = collections.Counter()
for t in T:
    sd[t["s"]].append(t); sd[t["d"]].append(t); gl[t["g"]] += 1
TB = [t for t in T if inb(t) and t["type"] == ty]
inner = lambda n: len(sd[n]) == 2 and gl[n] == 0 and all(inb(t) and t["type"] == ty for t in sd[n])
seen = set(); chains = []
for t0 in TB:
    if t0["id"] in seen: continue
    chain = [t0]; seen.add(t0["id"])
    ends = []
    for start in (t0["s"], t0["d"]):
        cur, node, part = t0, start, []
        while inner(node):
            nxt = [t for t in sd[node] if t["id"] != cur["id"]][0]
            if nxt["id"] in seen: break
            seen.add(nxt["id"]); part.append(nxt)
            node = nxt["d"] if nxt["s"] == node else nxt["s"]; cur = nxt
        ends.append((node, part))
    seq = ends[0][1][::-1] + [t0] + ends[1][1]
    chains.append((ends[0][0], ends[1][0], seq))
def lab(n): return f"{n}{'(' + names[n] + ')' if n in names else ''}[sd{len(sd[n])} g{gl[n]}]"
chains = [c for c in chains if len(c[2]) >= mn]
chains.sort(key=lambda c: min(t["x"] for t in c[2]))
for e1, e2, seq in chains:
    xs = [t["x"] for t in seq]; ys = [t["y"] for t in seq]
    top, bot = (e1, e2) if seq[0]["y"] <= seq[-1]["y"] else (e2, e1)
    print(f"len {len(seq):2d} x {min(xs):6.0f}-{max(xs):6.0f} y {min(ys):6.0f}-{max(ys):6.0f}  top {lab(top):28s} bottom {lab(bot):28s} gates {[t['g'] for t in sorted(seq, key=lambda t: t['y'])]}")
print(len(chains), "chains")
