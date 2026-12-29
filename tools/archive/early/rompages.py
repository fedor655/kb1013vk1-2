# log page transitions (from-page:step -> to-page:step, op) for H1 mapping
import sys, numpy as np
sys.path.insert(0, sys.argv[2])
from sm5a_emu import SM5A, rom_from_bits, disasm
bits = np.load(sys.argv[1]); NT = int(sys.argv[3])
def h1():
    m = {}
    for p in range(29):
        s = p if p <= 16 else p + 1
        pair, side = s >> 1, s & 1
        s1 = 2 * pair + 1 if pair % 2 == 0 else 2 * pair
        s2 = 2 * pair if pair % 2 == 0 else 2 * pair + 1
        m[s1 if side == 0 else s2] = p
    return m
pm = h1(); jof = {p: j for j, p in pm.items()}
cpu = SM5A(rom_from_bits(bits, pm))
st = {"prev": None, "n": 0, "last": []}
def tr(pc, op):
    pg = pc >> 6
    p = cpu.param if op in (0x5e, 0x5f) else None
    st["last"].append(f"{pg:02d}:{pc & 0x3f:02X} {disasm(op, p)}")
    st["last"] = st["last"][-6:]
    if st["prev"] is not None and pg != st["prev"]:
        print(f"#{st['n']:6d} -> {pg:02d}(j{jof.get(pg, -1):02d}):{pc & 0x3f:02X}   via {st['last'][-2]}")
    st["prev"] = pg; st["n"] += 1
cpu.trace = tr
cpu.run_ticks(NT)
print("W", "".join(f"{x:X}" for x in cpu.o) if hasattr(cpu, "o") else "")
