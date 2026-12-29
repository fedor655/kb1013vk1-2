# list all places that do TRS <y> (no SSR before) for given y, with 4 instructions of context before/after
import sys, numpy as np
sys.path.insert(0, sys.argv[2])
from sm5a_emu import lfsr_next, disasm
b = np.load(sys.argv[1]).astype(np.int32)
B = np.zeros((64, 30), np.int32)
for g in range(8): B[:63, :] |= b[:, 30 * g:30 * g + 30] << g
order = [0]
for _ in range(62): order.append(lfsr_next(order[-1]))
def decode(j):
    out = []; pl = 0; i = 0
    while i < 63:
        op = int(B[pl, j]); nx = lfsr_next(pl)
        if op in (0x5e, 0x5f):
            p = int(B[nx, j]); out.append((pl, disasm(op, p))); nx = lfsr_next(nx); i += 2
        else: out.append((pl, disasm(op))); i += 1
        pl = nx
    return out
want = sys.argv[3]
for j in [j for j in range(30) if j != 16]:
    c = decode(j)
    for i, (s, t) in enumerate(c):
        if t == want:
            ctx = [c[(i + d) % len(c)] for d in range(-4, 4)]
            print(f"j{j:02d} @{s:02X}: " + " | ".join(f"{x[1]}" for x in ctx[:4]) + "  >>" + ctx[4][1] + "<<  " + " | ".join(x[1] for x in ctx[5:]))
