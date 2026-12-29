# stage 3: page order by running the reference model
import sys, os, numpy as np
from collections import Counter
sys.path.insert(0, sys.argv[2])
from sm5a_emu import SM5A, rom_from_bits, DATA_COLUMNS, disasm
bits = np.load(sys.argv[1])
cands = {
    "k": {j: k for k, j in enumerate(DATA_COLUMNS)},
    "28-k": {j: 28 - k for k, j in enumerate(DATA_COLUMNS)},
}
for name, pm in cands.items():
    rom = rom_from_bits(bits, pm)
    cpu = SM5A(rom)
    pcs = Counter(); ops = Counter()
    cpu.trace = lambda pc, op: (pcs.__setitem__(pc, pcs[pc] + 1), ops.__setitem__(op, ops[op] + 1))
    cpu.run_ticks(32768 * 3)
    pages = Counter(pc >> 6 for pc in pcs.elements())
    print(f"== {name}: distinct pcs {len(pcs)}, instr {sum(pcs.values())}, illegal {cpu.illegal}, halted {cpu.halt}")
    print("   pages visited:", dict(sorted(pages.items())))
    print("   top ops:", [(disasm(o), n) for o, n in ops.most_common(12)])
    print("   W:", [f'{v:X}' for v in cpu.o], " W':", [f'{v:X}' for v in cpu.ox], " BP", cpu.bp)
