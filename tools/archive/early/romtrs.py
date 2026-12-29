# For the most frequent short-TRS targets, show what candidate library columns hold there.
import sys, numpy as np
from collections import Counter
sys.path.insert(0, sys.argv[2])
from sm5a_emu import lfsr_next, disasm
b = np.load(sys.argv[1]).astype(np.int32)
B = np.zeros((64, 30), np.int32)
for g in range(8): B[:63, :] |= b[:, 30 * g:30 * g + 30] << g
order = [0]
for _ in range(62): order.append(lfsr_next(order[-1]))
prev = {order[(i + 1) % 63]: order[i] for i in range(63)}
def decode(j):
    out = {}; pl = 0; i = 0
    while i < 63:
        op = int(B[pl, j]); nx = lfsr_next(pl)
        if op in (0x5e, 0x5f):
            p = int(B[nx, j]); out[pl] = disasm(op, p); out[nx] = "(param)"; nx = lfsr_next(nx); i += 2
        else: out[pl] = disasm(op); i += 1
        pl = nx
    return out
cols = [j for j in range(30) if j != 16]
code = {j: decode(j) for j in cols}
cnt = Counter()
for j in cols:
    c = code[j]
    for s in order:
        t = c[s]
        if t.startswith("TRS") and not c[prev[s]].startswith("SSR"):
            cnt[int(t.split()[1], 16)] += 1
cands = [int(x) for x in sys.argv[3].split(",")]
print("step cnt | " + " | ".join(f"j{j}: prev -> at" for j in cands))
for y, n in cnt.most_common(int(sys.argv[4]) if len(sys.argv) > 4 else 25):
    print(f"{y:02X} {n:3d} | " + " | ".join(f"{code[j][prev[y]][:9]:>9s} -> {code[j][y]:9s}" for j in cands))
