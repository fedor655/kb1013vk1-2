import sys, numpy as np
sys.path.insert(0, sys.argv[2])
from sm5a_emu import lfsr_next, DATA_COLUMNS, disasm
b = np.load(sys.argv[1]).astype(np.int32)
B = np.zeros((64, 29), np.int32)
for g in range(8):
    for k, j in enumerate(DATA_COLUMNS): B[:63, k] |= b[:, 30 * g + j] << g
N = int(sys.argv[3]) if len(sys.argv) > 3 else 8
for k, j in enumerate(DATA_COLUMNS):
    pl = 0; out = []
    for _ in range(N):
        op = B[pl, k]; pl2 = lfsr_next(pl)
        if op in (0x5e, 0x5f):
            out.append(disasm(op, B[pl2, k])); pl2 = lfsr_next(pl2)
        else: out.append(disasm(op))
        pl = pl2
    s1 = "S1" if j % 4 in (1, 2) else "S2"
    print(f"k={k:2d} j={j:2d} {s1}: " + " | ".join(out))
