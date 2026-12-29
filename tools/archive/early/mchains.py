"""mchains.py <netlist> [ref=<ram102 netlist>] [a:b ...]: (ids below are ram102 ids; with ref= they are translated by anchor devices) series p chains from the p(876) VDD-sourced nodes to the PL/page M nodes."""
import sys, json
nl = json.load(open(sys.argv[1])); T = nl["transistors"]
joins = [tuple(map(int, v.split(":"))) for v in sys.argv[2:] if ":" in v and "=" not in v]
REF = [v[4:] for v in sys.argv[2:] if v.startswith("ref=")]
NM = {832:"X0",829:"X1",850:"X2",853:"X3",838:"X4",840:"X5",885:"X6",844:"X7",1294:"b0",1292:"b1",834:"b2",836:"b3",856:"b5",842:"b6",868:"b7",
      846:"F846",886:"~846",935:"F935",891:"~935",1333:"F1333",930:"~1333",883:"F883",1232:"~883",890:"F890",872:"~890",918:"A",913:"B",903:"R",948:"S",876:"G876"}
MN = {2371:"M0",2280:"M1",2434:"M2",2308:"M3",2320:"M4",2335:"M5",1376:"PM0",1405:"PM1",1433:"PM2",1456:"PM3",1248:"PM4"}
G876, VDDP, VSSP = 876, 95, 102
if REF:
    sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
    from xlate import xlate
    ref = json.load(open(REF[0]))
    tr = xlate(ref, nl, list(NM) + list(MN) + [876, 95, 102])
    miss = [k for k, v in tr.items() if v is None]
    if miss: print("untranslated:", miss)
    NM = {tr[k]: v for k, v in NM.items() if tr.get(k) is not None}
    MN = {tr[k]: v for k, v in MN.items() if tr.get(k) is not None}
    G876, VDDP, VSSP = tr[876], tr[95], tr[102]
    inv4 = [t for t in nl["transistors"] if t["type"] == "n" and abs(t["x"] - 7766) < 1 and abs(t["y"] - 2253.5) < 1.5]
    if inv4:      # since ram103 the X4 input inverter exists: g = X4; of its S/D the footer bus has many devices, b4 few
        t4 = inv4[0]; NM = {k: v for k, v in NM.items() if v != "X4"}; NM[t4["g"]] = "X4"
        deg = lambda n: sum(1 for u in nl["transistors"] if n in (u["s"], u["d"]))
        NM[min((t4["s"], t4["d"]), key=deg)] = "b4"
    print("translated:", " ".join(f"{v}={k}" for k, v in sorted(NM.items(), key=lambda kv: kv[1])), "|", " ".join(f"{v}={k}" for k, v in MN.items()))
sd = {}
for i, t in enumerate(T):
    if t["type"] != "p": continue
    for k in ("s", "d"): sd.setdefault(t[k], []).append(i)
alias = {}
for a, b in joins: alias[a] = b
def nn(n): return alias.get(n, n)
if joins:
    for a, b in joins:
        sd.setdefault(b, []).extend(sd.get(a, []))
src = sorted({(t["d"] if t["s"] == VDDP else t["s"]) for t in T if t["type"] == "p" and t["g"] == G876 and VDDP in (t["s"], t["d"])})
print("sources", src)
res = []
def dfs(n, path, seen, depth):
    if n in MN: res.append((MN[n], path)); return
    if depth > 14: return
    for i in sd.get(n, []):
        t = T[i]; o = t["d"] if nn(t["s"]) == n or t["s"] == n else t["s"]
        o = nn(o)
        if o in seen or o in (VDDP, VSSP): continue
        dfs(o, path + [(NM.get(t["g"], str(t["g"])), int(t["x"]), int(t["y"]))], seen | {o}, depth + 1)
for s in src: dfs(s, [], {s}, 0)
for m, p in sorted(res, key=lambda r: (r[0], r[1][0][2])):
    print(m, " ".join(f"{g}" for g, x, y in p), "  y~", p[0][2], "x", p[0][1], "->", p[-1][1])
