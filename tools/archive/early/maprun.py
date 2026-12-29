# run one partial map with the mapsearch checks; print failure + last instructions
# usage: maprun.py bits tools "p:j,..." budget show
import sys, importlib.util, collections
spec = importlib.util.spec_from_file_location("ms", sys.argv[0].replace("maprun.py", "mapsearch_lib.py"))
ms = importlib.util.module_from_spec(spec); sys.argv_backup = list(sys.argv)
sys.argv = [sys.argv[0], sys.argv[1], sys.argv[2]]; spec.loader.exec_module(ms); sys.argv = sys.argv_backup
from sm5a_emu import disasm
pm = [None] * 32
for p, j in ms.FIXED.items(): pm[p] = j
for kv in sys.argv[3].split(","):
    if kv: p, j = kv.split(":"); pm[int(p)] = int(j)
budget = int(sys.argv[4]); show = int(sys.argv[5])
e = ms.Emu(pm); hist = collections.deque(maxlen=show)
def tr(pc, op):
    pg = pc >> 6; pp = e.param if op in (0x5e, 0x5f) else None
    hist.append(f"p{pg:02d}(j{pm[pg] if pg < 30 else -1:02d}):{pc & 0x3f:02X} {disasm(op, pp):9s} A={e.acc:X} B={e.bm:X}{e.bl:X} C={e.c} su={e.get_su():X} cb={e.cb} sub={int(e.rsub)} g={e.gamma}")
e.trace = tr
try:
    while e.n < budget: e.step()
    print("OK")
except Exception as x:
    print("\n".join(hist)); print("STOP:", type(x).__name__, x)
print("n", e.n, "ev", dict(e.ev)); print("pages", dict(sorted(e.pages.items())))
print("W ", "".join(f"{v:X}" for v in e.o), " W'", "".join(f"{v:X}" for v in e.ox), " bp", e.bp)
