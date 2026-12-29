# list mapping-independent cross-page references: SSR x ... TR/TRS y  (target page x, cb from COMCB context)
import sys, numpy as np, collections
sys.path.insert(0, sys.argv[2])
from sm5a_emu import lfsr_next, disasm
b = np.load(sys.argv[1]).astype(np.int32)
B = np.zeros((64, 30), np.int32)
for g in range(8): B[:63, :] |= b[:, 30 * g:30 * g + 30] << g
cols = [j for j in range(30) if j != 16]
def listing(j):
    out = []; pl = 0; i = 0
    while i < 63:
        op = int(B[pl, j]); nx = lfsr_next(pl); p = None
        if op in (0x5e, 0x5f): p = int(B[nx, j]); nx = lfsr_next(nx); i += 2
        else: i += 1
        out.append((pl, op, p)); pl = nx
    return out
L = {j: listing(j) for j in cols}
refs = collections.defaultdict(list)
for j in cols:
    lst = L[j]
    for k, (pl, op, p) in enumerate(lst):
        if 0x70 <= op <= 0x7f:
            x = op & 0xf
            # look ahead for the first TR/TRS/RTN, track COMCB
            cbt = 0
            # COMCB just before the SSR?
            if k > 0 and lst[k - 1][1] == 0x6d: cbt = 1
            for m in range(k + 1, min(k + 8, len(lst))):
                pl2, op2, _ = lst[m]
                if op2 == 0x6d: cbt ^= 1
                if op2 >= 0xc0:
                    if m == k + 1: refs[x].append((j, pl, "CALL", op2 & 0x3f, cbt))
                    break
                if 0x80 <= op2 < 0xc0:
                    refs[x].append((j, pl, "JUMP" if m > k + 1 else "jump", op2 & 0x3f, cbt)); break
                if op2 in (0x6e, 0x6f): refs[x].append((j, pl, "RTN-after-SSR", 0, cbt)); break
                if 0x70 <= op2 <= 0x7f: break
for x in range(16):
    rs = refs.get(x, [])
    print(f"page {x:2d} (+16 if cb): " + "  ".join(f"j{j:02d}:{pl:02X}->{kind}{'*' if cbt else ''} {y:02X}" for j, pl, kind, y, cbt in rs))
