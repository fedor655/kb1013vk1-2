"""pchains2.py <netlist> <target: net | x/y/term> [ref=<ram104 netlist>] [depth=18] [vdd=net,...]
Series p paths from VDD to the target node (backward DFS over p S/D), each as its gate literals; with X = opcode
(the decoders' polarity) the opcode mask of each path and the SM5A instructions it matches."""
import sys, os, json
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
a = sys.argv[1:]; nl = json.load(open(a[0])); T = nl["transistors"]
opt = dict(v.split("=", 1) for v in a[2:] if "=" in v)
NM104 = {832: "X0", 829: "X1", 850: "X2", 853: "X3", 855: "X4", 840: "X5", 886: "X6", 844: "X7",
         1295: "b0", 1293: "b1", 834: "b2", 836: "b3", 838: "b4", 857: "b5", 842: "b6", 869: "b7",
         846: "F846", 887: "~846", 1334: "F1333", 931: "~1333", 884: "F883", 1233: "~883", 891: "F890", 873: "~890",
         936: "F935", 892: "~935", 877: "G876", 919: "A", 914: "B", 904: "R", 949: "S"}
names = {int(k): v.get("name") for k, v in nl["nets"].items() if v.get("name")}
VDD = {n for n, s in names.items() if s == "VDD"} | {int(v) for v in opt.get("vdd", "").split(",") if v}
VSS = {n for n, s in names.items() if s == "VSS"}
NM = dict(NM104)
if opt.get("ref"):
    from xlate import xlate
    tr = xlate(json.load(open(opt["ref"])), nl, list(NM104))
    NM = {tr[k]: v for k, v in NM104.items() if tr.get(k) is not None}
def resolve(s):
    if "/" not in s: return int(s)
    x, y, k = s.split("/"); x, y = float(x), float(y)
    t = min(T, key=lambda t: (t["x"] - x) ** 2 + (t["y"] - y) ** 2); return t[k]
tgt = resolve(a[1]); depth = int(opt.get("depth", 18))
adj = defaultdict(list)
for t in T:
    if t["type"] == "p":
        for k in ("s", "d"): adj[t[k]].append(t)
res = []
def dfs(n, path, seen):
    if len(path) > depth: return
    for t in adj.get(n, []):
        o = t["d"] if t["s"] == n else t["s"]
        if o in VSS or o in seen or o is None: continue
        step = (NM.get(t["g"], names.get(t["g"], str(t["g"]))), t["x"], t["y"])
        if o in VDD: res.append([step] + path); continue
        dfs(o, [step] + path, seen | {o})
dfs(tgt, [], {tgt})
MNEM = {0x00: "SKIP", 0x01: "ATR", 0x02: "SBM", 0x03: "ATBP", 0x08: "ADD", 0x09: "ADDC", 0x0a: "COMA", 0x0b: "EXBLA",
        0x50: "TAL", 0x51: "TB", 0x52: "TC", 0x53: "TAM", 0x58: "TIS", 0x59: "PTW", 0x5a: "TA0", 0x5b: "TABL", 0x5c: "TW",
        0x5d: "DTW", 0x5e: "CEND/DTA", 0x5f: "LBL", 0x60: "COMCN", 0x61: "PDTW", 0x62: "WR", 0x63: "WS", 0x64: "INCB",
        0x65: "IDIV", 0x66: "RC", 0x67: "SC", 0x68: "RMF", 0x69: "SMF", 0x6a: "KTA", 0x6b: "RBM", 0x6c: "DECB",
        0x6d: "COMCB", 0x6e: "RTN", 0x6f: "RTNS"}
def mn(op):
    hi, q = op & 0xf0, op & 0xfc
    for h, s in ((0x20, "LAX"), (0x30, "ADX"), (0x40, "LB"), (0x70, "SSR")):
        if hi == h: return s
    if op >= 0xc0: return "TRS"
    if op >= 0x80: return "TR"
    d = {0x04: "RM", 0x0c: "SM", 0x10: "EXC", 0x14: "EXCI", 0x18: "LDA", 0x1c: "EXCD", 0x54: "TM"}
    return d.get(q) or MNEM.get(op, f"?{op:02X}")
print(f"target {tgt}: {len(res)} paths from VDD")
for p in sorted(res, key=lambda p: (p[-1][2], p[0][1])):
    lits = [g for g, x, y in p]; want = {}; bad = False
    for g in lits:
        if len(g) == 2 and g[0] in "Xb" and g[1].isdigit():
            k = int(g[1]); v = 0 if g[0] == "X" else 1
            if want.get(k, v) != v: bad = True
            want[k] = v
    mask = "".join(str(want[k]) if k in want else "-" for k in range(7, -1, -1))
    ops = [o for o in range(256) if all(((o >> k) & 1) == v for k, v in want.items())]
    ms = []
    for o in ops:
        m = mn(o)
        if m not in ms: ms.append(m)
    other = [g for g in lits if not (len(g) == 2 and g[0] in "Xb" and g[1].isdigit())]
    print(f"  {mask} {'(contradictory) ' if bad else ''}{len(ops):3d} ops {'/'.join(ms[:8])}{'...' if len(ms) > 8 else ''}"
          f"  other {other}  [{' '.join(lits)}]  y {p[-1][2]:.0f}")
