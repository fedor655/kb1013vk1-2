# ROM coverage of a scripted scenario: executed (page, PL) set -> json
# usage: cov.py bits tools mapfile out.json END "t:+key,t:-key,..."
import sys, importlib.util, json
spec = importlib.util.spec_from_file_location("sc", sys.argv[0].replace("cov.py", "scen.py"))
sc = importlib.util.module_from_spec(spec); argv = list(sys.argv)
sys.argv = [argv[0].replace("cov.py", "scen.py"), argv[1], argv[2]]; spec.loader.exec_module(sc); sys.argv = argv
pm = [None] * 32
for p, j in sc.ms.FIXED.items(): pm[p] = j
for kv in open(argv[3]).read().strip().split(","): p, j = kv.split(":"); pm[int(p)] = int(j)
END = float(argv[5]); script = []
for it in argv[6].split(","):
    if it: t, a = it.split(":"); script.append((float(t), a))
script.sort()
g = sc.Game(pm); cov = set(); par = set()
def tr(pc, op):
    cov.add(pc)
    if op in (0x5e, 0x5f): par.add((pc & ~0x3f) | sc.ms.lfsr_next(pc & 0x3f))
g.trace = tr
si = 0; err = "OK"
try:
    while g.n < END * sc.IPS:
        tt = g.n / sc.IPS
        while si < len(script) and script[si][0] <= tt:
            a = script[si][1]; row, bit = sc.BTN[a[1:]]
            g.rows[row] = g.rows[row] | bit if a[0] == "+" else g.rows[row] & ~bit; si += 1
        g.step()
except Exception as x:
    err = f"{type(x).__name__}: {x}"
fr = "".join(f"{d:X}" for d in g.frames[-1]) if g.frames else ""
json.dump({"cov": sorted(cov), "par": sorted(par), "err": err, "digits": fr, "ev": dict(g.ev)}, open(argv[4], "w"))
print(argv[4].split("/")[-1], err, "cov", len(cov), "digits", fr)
