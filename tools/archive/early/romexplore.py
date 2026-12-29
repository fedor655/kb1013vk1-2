# Run the emulator with a partial page->column map; stop when an unmapped page is entered.
# usage: romexplore.py bits tools "p:j,p:j,..." [maxinstr] [show_last]
import sys, numpy as np
sys.path.insert(0, sys.argv[2])
from sm5a_emu import SM5A, rom_from_bits, disasm
bits = np.load(sys.argv[1])
pm = {}
for kv in sys.argv[3].split(","):
    if kv: p, j = kv.split(":"); pm[int(j)] = int(p)
maxn = int(sys.argv[4]) if len(sys.argv) > 4 else 200000
show = int(sys.argv[5]) if len(sys.argv) > 5 else 25
mapped = set(pm.values())
jof = {p: j for j, p in pm.items()}
cpu = SM5A(rom_from_bits(bits, pm), trs_field=int(sys.argv[6]) if len(sys.argv) > 6 else 1)
hist = []; n = [0]; visits = {}
class Stop(Exception): pass
def tr(pc, op):
    pg = pc >> 6
    pp = cpu.param if op in (0x5e, 0x5f) else None
    hist.append(f"{pg:02d}(j{jof.get(pg, -1):02d}):{pc & 0x3f:02X} {op:02X} {disasm(op, pp):9s} A={cpu.acc:X} B={cpu.bm:X}{cpu.bl:X} C={cpu.c} su={cpu.get_su():X} cb={cpu.cb} sub={int(cpu.rsub)}")
    del hist[:-show]
    visits[pg] = visits.get(pg, 0) + 1
    n[0] += 1
    if pg % 32 not in mapped and not (pg >= 29 and 28 in mapped):
        raise Stop(f"entered unmapped page {pg} step {pc & 0x3f:02X} after {n[0]} instr")
    if n[0] >= maxn: raise Stop(f"limit {maxn}")
cpu.trace = tr
try:
    cpu.run_ticks(10 ** 9)
except Stop as e:
    print("\n".join(hist)); print("STOP:", e)
print("visits:", dict(sorted(visits.items())))
print("W ", "".join(f"{x:X}" for x in getattr(cpu, "o", [])), " W'", "".join(f"{x:X}" for x in getattr(cpu, "ox", [])), " bp", getattr(cpu, "bp", None))
