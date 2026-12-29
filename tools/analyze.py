"""CMOS sanity analysis of an extracted transistor netlist.

Usage: python -I analyze.py <netlist.json> [vdd_net vss_net] [--region x0 x1 y0 y1]

* guesses VDD / VSS (largest p / n source nets) unless given
* splits transistors into channel-connected components (stages)
* for every stage evaluates each output node over all input combinations:
    static CMOS gate  -> exactly one of pull-up / pull-down conducts, prints its function
    otherwise         -> reports floating / fighting combinations (pass gates,
                         latches, dynamic nodes or extraction errors)
"""
import sys, json, itertools
from collections import defaultdict, Counter

args = sys.argv[1:]
region = None
if "--region" in args:
    i = args.index("--region"); region = tuple(float(v) for v in args[i + 1:i + 5]); args = args[:i] + args[i + 5:]
nl = json.load(open(args[0]))
T = [t for t in nl["transistors"] if t["type"] in ("n", "p") and t["g"] is not None]
if region:
    x0, x1, y0, y1 = region
    T = [t for t in T if x0 <= t["x"] <= x1 and y0 <= t["y"] <= y1]

# ---------------------------------------------------------------- power nets
pcount, ncount = Counter(), Counter()
for t in T:
    for k in ("s", "d"):
        (pcount if t["type"] == "p" else ncount)[t[k]] += 1
if len(args) >= 3:
    VDDS = {int(v) for v in args[1].split(",")}; VSSS = {int(v) for v in args[2].split(",")}
elif any(v.get("name") in ("VDD", "VSS") for v in nl["nets"].values()):
    VDDS = {int(k) for k, v in nl["nets"].items() if v.get("name") == "VDD"}
    VSSS = {int(k) for k, v in nl["nets"].items() if v.get("name") == "VSS"}
else:
    VDDS = {pcount.most_common(1)[0][0]}
    VSSS = {ncount.most_common(1)[0][0]}
# all rail pieces are treated as one node each
VDD, VSS = "VDD", "VSS"
for t in T:
    for k in ("s", "d", "g"):
        if t[k] in VDDS: t[k] = VDD
        elif t[k] in VSSS: t[k] = VSS
print(f"transistors {len(T)} (n {sum(t['type']=='n' for t in T)}, p {sum(t['type']=='p' for t in T)})")
print("most connected p-S/D nets:", pcount.most_common(4), " n-S/D nets:", ncount.most_common(4))
print(f"VDD = nets {sorted(VDDS)}, VSS = nets {sorted(VSSS)}")
nets_info = nl["nets"]

# ---------------------------------------------------------------- stages (channel-connected components)
rails = {VDD, VSS}
par = {}
def f(a):
    par.setdefault(a, a)
    while par[a] != a:
        par[a] = par[par[a]]; a = par[a]
    return a
for t in T:
    a, b = t["s"], t["d"]
    nodes = [n for n in (a, b) if n not in rails]
    if len(nodes) == 2: par[f(nodes[0])] = f(nodes[1])
    for n in nodes: f(n)
stage_of_t = {}
stages = defaultdict(list)
for t in T:
    nodes = [n for n in (t["s"], t["d"]) if n not in rails]
    key = f(nodes[0]) if nodes else ("rail-rail", t["id"])
    stages[key].append(t)

gate_nets = Counter(t["g"] for t in T)
def is_port(n):
    return nets_info.get(str(n), {}).get("port", False)

def conducts(ts, a, b, val):
    """is there a conducting path between nets a and b given gate values"""
    adj = defaultdict(list)
    for t in ts:
        g = val.get(t["g"])
        if g is None: continue
        on = (g == 1) if t["type"] == "n" else (g == 0)
        if on:
            adj[t["s"]].append(t["d"]); adj[t["d"]].append(t["s"])
    seen, st = {a}, [a]
    while st:
        x = st.pop()
        if x == b: return True
        for y in adj[x]:
            if y not in seen and (y not in rails or y == b):
                seen.add(y); st.append(y)
    return False

def fmt_fn(inputs, table):
    """sum-of-products of the HIGH output rows, inputs named N<net>"""
    if all(v == 1 for v in table.values()): return "1"
    if all(v == 0 for v in table.values()): return "0"
    ones = [k for k, v in table.items() if v == 1]
    # try recognising simple shapes
    n = len(inputs)
    if n == 1:
        return f"NOT N{inputs[0]}" if table[(0,)] == 1 else f"N{inputs[0]}"
    if len(ones) == 1 and ones[0] == tuple([0] * n):
        return "NOR(" + ", ".join(f"N{i}" for i in inputs) + ")"
    zeros = [k for k, v in table.items() if v == 0]
    if len(zeros) == 1 and zeros[0] == tuple([1] * n):
        return "NAND(" + ", ".join(f"N{i}" for i in inputs) + ")"
    terms = []
    for k in ones:
        terms.append("&".join((f"N{i}" if b else f"!N{i}") for i, b in zip(inputs, k)))
    return " | ".join(terms)

report = []
summary = Counter()
for key, ts in sorted(stages.items(), key=lambda kv: min(t["y"] for t in kv[1])):
    nodes = sorted({n for t in ts for n in (t["s"], t["d"]) if n not in rails}, key=str)
    inputs = sorted({t["g"] for t in ts if t["g"] not in rails}, key=str)
    touches_vdd = any(VDD in (t["s"], t["d"]) for t in ts)
    touches_vss = any(VSS in (t["s"], t["d"]) for t in ts)
    # outputs: nodes that drive some gate, or are ports
    outs = [n for n in nodes if gate_nets.get(n) or is_port(n)]
    if not outs: outs = nodes
    if len(inputs) > 10:
        report.append(f"stage at y~{min(t['y'] for t in ts):.0f}: {len(ts)} T, too many inputs ({len(inputs)})"); continue
    for o in outs:
        table, bad = {}, []
        for vals in itertools.product((0, 1), repeat=len(inputs)):
            val = dict(zip(inputs, vals)); val[VDD] = 1; val[VSS] = 0
            up = conducts(ts, o, VDD, val); dn = conducts(ts, o, VSS, val)
            if up and not dn: table[vals] = 1
            elif dn and not up: table[vals] = 0
            else: bad.append((vals, "fight" if up and dn else "float"))
        ids = [t["id"] for t in ts]
        types = Counter(t["type"] for t in ts)
        loc = f"({min(t['x'] for t in ts):.0f}-{max(t['x'] for t in ts):.0f},{min(t['y'] for t in ts):.0f}-{max(t['y'] for t in ts):.0f})"
        if not bad:
            fn = fmt_fn(inputs, table)
            report.append(f"OK    N{o} = {fn:40s}  [{types['p']}p+{types['n']}n] T{ids} at {loc}")
            summary["static"] += 1
        else:
            kinds = Counter(k for _, k in bad)
            # pass structures: stage connects to other signal nets via S/D
            report.append(f"CHECK N{o}: {len(bad)}/{2**len(inputs)} input combos {dict(kinds)}; inputs {['N%s'%i for i in inputs]} "
                          f"[{types['p']}p+{types['n']}n] T{ids} at {loc} vdd={touches_vdd} vss={touches_vss} port={is_port(o)}")
            summary["check"] += 1
print("\n".join(report))
print("summary:", dict(summary))
