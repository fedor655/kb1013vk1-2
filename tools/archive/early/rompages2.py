import sys, numpy as np
sys.path.insert(0, sys.argv[2])
from sm5a_emu import SM5A, rom_from_bits, disasm
bits = np.load(sys.argv[1]); pm = {}
for kv in sys.argv[3].split(","):
    p, j = kv.split(":"); pm[int(j)] = int(p)
jof = {p: j for j, p in pm.items()}
cpu = SM5A(rom_from_bits(bits, pm), trs_field=int(sys.argv[5]))
st = {"prev": None, "n": 0, "last": []}
def tr(pc, op):
    pg = pc >> 6
    p = cpu.param if op in (0x5e, 0x5f) else None
    st["last"].append(f"{pg:02d}:{pc & 0x3f:02X} {disasm(op, p)}"); st["last"] = st["last"][-3:]
    if st["prev"] is not None and pg != st["prev"] and st["n"] < int(sys.argv[6]):
        print(f"#{st['n']:6d} -> {pg:02d}(j{jof.get(pg & 31 if pg < 29 else 28, -1):02d}):{pc & 0x3f:02X} sub={int(cpu.rsub)}  via {st['last'][-2]}")
    st["prev"] = pg; st["n"] += 1
cpu.trace = tr
cpu.run_ticks(int(sys.argv[4]))
print("instr", st["n"], "W", "".join(f"{x:X}" for x in cpu.o), "W'", "".join(f"{x:X}" for x in cpu.ox), "bp", cpu.bp)
