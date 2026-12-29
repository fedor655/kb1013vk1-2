import sys, numpy as np
from collections import Counter
sys.path.insert(0, sys.argv[2])
from sm5a_emu import SM5A, rom_from_bits, DATA_COLUMNS, disasm
bits = np.load(sys.argv[1])

def h1(side0_is_s1=True):
    m = {}
    for p in range(29):
        s = p if p <= 16 else p + 1
        pair, side = s >> 1, s & 1
        s1 = 2 * pair + 1 if pair % 2 == 0 else 2 * pair
        s2 = 2 * pair if pair % 2 == 0 else 2 * pair + 1
        j = (s1 if side == 0 else s2) if side0_is_s1 else (s2 if side == 0 else s1)
        m[j] = p
    return m
cands = {"H1": h1(True), "H2": h1(False), "k": {j: k for k, j in enumerate(DATA_COLUMNS)},
         "rot1": {j: (k - 1) % 29 for k, j in enumerate(DATA_COLUMNS)}}
for name, pm in cands.items():
    assert sorted(pm.values()) == list(range(29)), name
    cpu = SM5A(rom_from_bits(bits, pm))
    pcs = Counter(); ops = Counter(); halts = [0]
    def tr(pc, op):
        pcs[pc] += 1; ops[op] += 1
    cpu.trace = tr
    segs = []
    for sec in range(6):
        cpu.run_ticks(32768)
        segs.append(("".join(f"{v:X}" for v in cpu.o), "".join(f"{v:X}" for v in cpu.ox), cpu.bp))
    pages = Counter(pc >> 6 for pc in pcs.elements())
    print(f"== {name}: distinct pcs {len(pcs)}, instr {sum(pcs.values())}, illegal {cpu.illegal}, halted {cpu.halt}")
    print("   pages:", dict(sorted(pages.items())))
    print("   ops:", [(disasm(o), n) for o, n in ops.most_common(14)])
    print("   W/W'/BP per second:", segs)
