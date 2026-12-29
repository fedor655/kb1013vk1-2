# run one map with the Game A scenario and log KTA reads / page flow around the press
import sys, importlib.util, collections
spec = importlib.util.spec_from_file_location("sc", sys.argv[0].replace("scen1.py", "scen.py"))
sc = importlib.util.module_from_spec(spec); argv = list(sys.argv); sys.argv = [argv[0].replace("scen1.py", "scen.py"), argv[1], argv[2]]
spec.loader.exec_module(sc); sys.argv = argv
from sm5a_emu import disasm
ms = sc.ms
pm = [None] * 32
for p, j in ms.FIXED.items(): pm[p] = j
for kv in argv[3].split(","):
    if kv: p, j = kv.split(":"); pm[int(p)] = int(j)
g = sc.Game(pm)
kta = collections.Counter(); log = []
def tr(pc, op):
    pg = pc >> 6
    if op == 0x6a:
        mux = ((~g.r) & 0xe) >> 1; kta[(mux, g.kval(), f"p{pg}:{pc & 0x3f:02X}")] += 1
    if 3.95 * sc.IPS < g.n < 4.6 * sc.IPS and len(log) < 4000:
        pp = g.param if op in (0x5e, 0x5f) else None
        log.append(f"{g.n / sc.IPS:7.4f} p{pg:02d}(j{pm[pg] if pg < 30 else -1:02d}):{pc & 0x3f:02X} {disasm(op, pp):9s} A={g.acc:X} B={g.bm:X}{g.bl:X} C={g.c} R={g.r:X} su={g.get_su():X} cb={g.cb} sub={int(g.rsub)}")
g.trace = tr
script = [(4.0, "+gamea"), (4.3, "-gamea"), (6.0, None)]
try:
    for t, a in script:
        while g.n < t * sc.IPS: g.step()
        if a:
            row, bit = sc.BTN[a[1:]]; g.rows[row] = g.rows[row] | bit if a[0] == "+" else g.rows[row] & ~bit
    print("OK")
except Exception as x: print("STOP", x)
print("KTA (mux,k,where):", dict(kta))
pages = collections.Counter(l.split()[1].split(":")[0] for l in log)
print("pages during press:", dict(pages))
for l in log[:: max(1, len(log) // 60)]: print(l)
