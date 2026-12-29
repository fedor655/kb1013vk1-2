"""mixdiff.py <old netlist> <new netlist> : the mixed nets (>= 5 n and >= 5 p source/drain terminals) of the new build
that are new or grew, with the old nets their terminals came from (matched by transistor position)."""
import sys, json, collections
A = json.load(open(sys.argv[1])); B = json.load(open(sys.argv[2]))
def sd(nl):
    m = collections.defaultdict(list)
    for t in nl["transistors"]:
        for k in ("s", "d"): m[t[k]].append((round(t["x"]), round(t["y"]), t["type"], k))
    return m
ma, mb = sd(A), sd(B)
names_b = {int(k): v.get("name") for k, v in B["nets"].items()}
where_a = {}
for n, L in ma.items():
    for p in L: where_a[(p[0], p[1], p[3])] = n
def mixed(L):
    c = collections.Counter(p[2] for p in L); return c["n"] >= 5 and c["p"] >= 5, c
oldmix = {n for n, L in ma.items() if mixed(L)[0]}
tot = 0
for n, L in sorted(mb.items(), key=lambda kv: -len(kv[1])):
    mx, c = mixed(L)
    if not mx: continue
    src = collections.Counter(where_a.get((p[0], p[1], p[3])) for p in L)
    big = src.most_common(1)[0][0]
    ca = mixed(ma.get(big, []))[1]
    if big in oldmix and ca["n"] + ca["p"] >= c["n"] + c["p"] - 0 and len(src) == 1: continue
    xs = [p[0] for p in L]; ys = [p[1] for p in L]
    tot += 1
    print(f"net {n} {names_b.get(n) or ''}: {c['n']}n/{c['p']}p  x {min(xs)}-{max(xs)} y {min(ys)}-{max(ys)}  from old "
          + ", ".join(f"{k}({'mixed ' if k in oldmix else ''}{dict(mixed(ma.get(k, []))[1])}):{v}" for k, v in src.most_common(5)))
print(tot, "new or grown mixed nets")
