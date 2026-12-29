"""declit.py <netlist>: series chains of literal-gated devices (X lines and their complements anywhere), with the
opcode sets they decode under both polarity hypotheses (X = opcode / X = NOT opcode)."""
import sys, json, collections
nl = json.load(open(sys.argv[1])); T = nl["transistors"]
X = [832, 829, 850, 853, 838, 840, 885, 844]
lit = {n: (k, 1) for k, n in enumerate(X)}      # (bit, 1 = X line)
# complements: any inverter p(X)+n(X) sharing an output
outs = collections.defaultdict(lambda: collections.defaultdict(set))
for t in T:
    if t["g"] in lit:
        for a, b in ((t["s"], t["d"]), (t["d"], t["s"])):
            outs[t["g"]][a].add(t["type"])
sup = {95, 91, 102, 90, 1293}
for xn, d in outs.items():
    for o, ty in d.items():
        if ty == {"p", "n"} and o not in sup and o not in lit:
            # output must have the other terminals at supplies
            lit.setdefault(o, (lit[xn][0], 0))
print("literals:", {n: (f"X{k}" if p else f"b{k}") for n, (k, p) in lit.items()})
sd = collections.defaultdict(list)
for i, t in enumerate(T):
    if t["g"] in lit:
        sd[t["s"]].append(i); sd[t["d"]].append(i)
# union devices sharing a net with exactly two literal devices and no others
alls = collections.Counter()
for t in T: alls[t["s"]] += 1; alls[t["d"]] += 1
par = {}
def f(a):
    while par.setdefault(a, a) != a: a = par[a]
    return a
for n, l in sd.items():
    if len(l) == 2 and alls[n] == 2 and n not in sup:
        par[f(l[0])] = f(l[1])
grp = collections.defaultdict(list)
for i, t in enumerate(T):
    if t["g"] in lit: grp[f(i)].append(i)
def opset(lits, xpol):
    s = []
    for op in range(256):
        ok = True
        for k, p, ty in lits:
            bit = (op >> k) & 1
            xv = bit if xpol else 1 - bit
            v = xv if p else 1 - xv
            if (ty == "p" and v != 0) or (ty == "n" and v != 1): ok = False; break
        if ok: s.append(op)
    return s
def fmt(s):
    if not s: return "-"
    if len(s) > 12: return f"{len(s)} ops {s[0]:02X}..{s[-1]:02X}"
    return " ".join(f"{o:02X}" for o in s)
rows = []
for r, l in grp.items():
    if len(l) < 3: continue
    ty = {T[i]["type"] for i in l}
    if len(ty) != 1: continue
    ty = ty.pop()
    lits = [(lit[T[i]["g"]][0], lit[T[i]["g"]][1], ty) for i in l]
    if len({k for k, p, _ in lits}) != len(lits): continue
    xs = [T[i]["x"] for i in l]; ys = [T[i]["y"] for i in l]
    name = " ".join(sorted((f"X{k}" if p else f"b{k}") for k, p, _ in lits))
    rows.append((min(ys), min(xs), ty, len(l), name, fmt(opset(lits, 1)), fmt(opset(lits, 0))))
for r in sorted(rows): print(f"y{r[0]:7.1f} x{r[1]:7.1f} {r[2]} n{r[3]}  {r[4]:28s} X=op: {r[5]:40s} X=~op: {r[6]}")
