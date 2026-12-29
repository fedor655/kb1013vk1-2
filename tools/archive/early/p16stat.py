# For plain TRS y calls (prev op not SSR), check landing quality in each candidate column
import sys, numpy as np, collections
sys.path.insert(0, sys.argv[2])
from sm5a_emu import lfsr_next, disasm
b = np.load(sys.argv[1]).astype(np.int32)
B = np.zeros((30, 64), np.int32)
for g in range(8): B[:, :63] |= (b[:, 30 * g:30 * g + 30].T << g)
def listing(j):
    out = []; pl = 0; i = 0
    while i < 63:
        op = int(B[j, pl]); nx = lfsr_next(pl); p = None
        if op in (0x5e, 0x5f): p = int(B[j, nx]); nx = lfsr_next(nx); i += 2
        else: i += 1
        out.append((pl, op, p)); pl = nx
    return out
L = {j: listing(j) for j in range(30) if j != 16}
PAR = {j: set(lfsr_next(pl) for pl, op, p in L[j] if op in (0x5e, 0x5f)) for j in L}
PREV = {}
for j in L:
    lst = L[j]; PREV[j] = {}
    for k, (pl, op, p) in enumerate(lst): PREV[j][pl] = lst[k - 1][1] if k > 0 else lst[-1][1]
targets = collections.Counter()
for j in L:
    lst = L[j]
    for k, (pl, op, p) in enumerate(lst):
        if op >= 0xc0 and not (k > 0 and 0x70 <= lst[k - 1][1] <= 0x7f):
            targets[op & 0x3f] += 1
print("distinct plain-TRS targets:", len(targets), " total calls:", sum(targets.values()))
uncond = lambda op: op in (0x6e, 0x6f) or 0x80 <= op < 0xc0
for j in sorted(L):
    par = sum(c for y, c in targets.items() if y in PAR[j])
    after = sum(c for y, c in targets.items() if y not in PAR[j] and uncond(PREV[j].get(y, 0)))
    rtn = sum(1 for pl, op, p in L[j] if op in (0x6e, 0x6f))
    trs = sum(1 for pl, op, p in L[j] if op >= 0xc0)
    print(f"j{j:02d}: calls into params {par:3d}   entries after RTN/TR {after:3d}   RTNs {rtn:2d}  TRS {trs:2d}")
