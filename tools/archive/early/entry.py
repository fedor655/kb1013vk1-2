# preview code at a given step in every column (LFSR order), marking param positions
import sys, numpy as np
sys.path.insert(0, sys.argv[2])
from sm5a_emu import lfsr_next, disasm
b = np.load(sys.argv[1]).astype(np.int32)
B = np.zeros((64, 30), np.int32)
for g in range(8): B[:63, :] |= b[:, 30 * g:30 * g + 30] << g
step = int(sys.argv[3], 16); N = int(sys.argv[4]) if len(sys.argv) > 4 else 10
cols = [int(x) for x in sys.argv[5].split(",")] if len(sys.argv) > 5 else [j for j in range(30) if j != 16]
def params(j):
    ps = set(); pl = 0; i = 0
    while i < 63:
        op = int(B[pl, j]); nx = lfsr_next(pl)
        if op in (0x5e, 0x5f): ps.add(nx); nx = lfsr_next(nx); i += 2
        else: i += 1
        pl = nx
    return ps
for j in cols:
    P = params(j); pl = step; out = []
    pre = [k for k in range(64) if lfsr_next(k) == step and k != 63]
    prev = pre[0] if pre else None
    pv = disasm(int(B[prev, j])) if prev is not None and prev not in P else "(param)" if prev is not None else "-"
    for _ in range(N):
        op = int(B[pl, j]); nx = lfsr_next(pl)
        if op in (0x5e, 0x5f): out.append(disasm(op, int(B[nx, j]))); nx = lfsr_next(nx)
        else: out.append(disasm(op))
        pl = nx
    flag = " PARAM!" if step in P else ""
    print(f"j{j:02d} [{pv:>8s}] {' | '.join(out)}{flag}")
