# page-transition statistics in a scripted run: (from page:step op) -> to page, with cb/rsub
import sys, importlib.util, collections
spec = importlib.util.spec_from_file_location("sc", sys.argv[0].replace("ptrans.py", "scen.py"))
sc = importlib.util.module_from_spec(spec); argv = list(sys.argv)
sys.argv = [argv[0].replace("ptrans.py", "scen.py"), argv[1], argv[2]]; spec.loader.exec_module(sc); sys.argv = argv
from sm5a_emu import disasm
pm = [None] * 32
for p, j in sc.ms.FIXED.items(): pm[p] = j
for kv in open(argv[3]).read().strip().split(","): p, j = kv.split(":"); pm[int(p)] = int(j)
END = float(argv[4]); script = []
for it in argv[5].split(","):
    if it: t, a = it.split(":"); script.append((float(t), a))
g = sc.Game(pm); tr = collections.Counter(); last = [None]
def cb_(pc, op): last[0] = (pc, op, g.rsub, g.cb, g.get_su())
g.trace = cb_
si = 0
while g.n < END * sc.IPS:
    tt = g.n / sc.IPS
    while si < len(script) and script[si][0] <= tt:
        a = script[si][1]; row, bit = sc.BTN[a[1:]]
        g.rows[row] = g.rows[row] | bit if a[0] == "+" else g.rows[row] & ~bit; si += 1
    p0 = g.pc >> 6; g.step(); p1 = g.pc >> 6
    if p1 != p0 and last[0]:
        pc, op, rs, cb, su = last[0]
        tr[(pc >> 6, pc & 63, disasm(op), rs, cb, p1)] += 1
for k, v in sorted(tr.items(), key=lambda kv: (kv[0][5], kv[0][0])):
    if k[5] >= 16 or k[0] >= 16: print(f"p{k[0]:2d}:{k[1]:02X} {k[2]:8s} sub={int(k[3])} cb={k[4]} -> p{k[5]:2d}  x{v}")
