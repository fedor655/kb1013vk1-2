# orphan (externally-entered) steps per column vs. SSR-based references to each page
import sys, collections, numpy as np
sys.path.insert(0, sys.argv[2])
from sm5a_emu import lfsr_next, disasm
b = np.load(sys.argv[1]).astype(np.int32)
B = np.zeros((30, 64), np.int32)
for g in range(8): B[:, :63] |= (b[:, 30 * g:30 * g + 30].T << g)
SKIPPERS = lambda op: (0x30 <= op <= 0x3f and op != 0x3a) or op in (0x09, 0x50, 0x51, 0x52, 0x53, 0x58, 0x5a, 0x5b, 0x64, 0x6c) or (op & 0xfc) in (0x54, 0x14, 0x1c)
def listing(j):
    out = []; pl = 0; i = 0
    while i < 63:
        op = int(B[j, pl]); nx = lfsr_next(pl); p = None
        if op in (0x5e, 0x5f): p = int(B[j, nx]); nx = lfsr_next(nx); i += 2
        else: i += 1
        out.append((pl, op, p)); pl = nx
    return out
cols = [j for j in range(30) if j != 16]
L = {j: listing(j) for j in cols}
orph = {}
for j in cols:
    lst = L[j]; n = len(lst); has = collections.defaultdict(bool)
    for k, (pl, op, p) in enumerate(lst):
        nxt = lst[(k + 1) % n][0]; nxt2 = lst[(k + 2) % n][0]
        uncond = (0x80 <= op < 0xc0) or op in (0x6e, 0x6f)
        prev_ssr = k > 0 and 0x70 <= lst[k - 1][1] <= 0x7f
        if not uncond: has[nxt] = True
        if SKIPPERS(op) or (0x20 <= op <= 0x2f): has[nxt2] = True
        if 0x80 <= op < 0xc0 and not prev_ssr: has[op & 0x3f] = True
    orph[j] = [pl for pl, op, p in lst if not has[pl]]
# references (page x, step y) from SSR x; TR/TRS y  (cb context ignored -> x in 0..15; COMCB-marked separately)
refs = collections.defaultdict(set); refs_cb = collections.defaultdict(set)
for j in cols:
    lst = L[j]
    for k, (pl, op, p) in enumerate(lst):
        if 0x70 <= op <= 0x7f:
            x = op & 0xf; cbt = k > 0 and lst[k - 1][1] == 0x6d
            for m in range(k + 1, min(k + 6, len(lst))):
                op2 = lst[m][1]
                if op2 == 0x6d: cbt = not cbt
                if op2 >= 0x80 and (op2 >= 0xc0 and m == k + 1 or op2 < 0xc0):
                    (refs_cb if cbt else refs)[x].add((op2 & 0x3f, j)); break
                if op2 >= 0xc0 or 0x70 <= op2 <= 0x7f or op2 in (0x6e, 0x6f): break
for j in cols: print(f"j{j:02d} orphans: {' '.join(f'{s:02X}' for s in sorted(orph[j]))}")
print()
for x in range(16):
    ys = sorted({y for y, _ in refs[x]})
    print(f"page {x:2d} refs steps: {' '.join(f'{y:02X}' for y in ys)}   (cb-toggled -> page {x+16}: {' '.join(sorted({f'{y:02X}' for y, _ in refs_cb[x]}))})")
print()
# score matrix: for page x (0..15 using plain refs), fraction of ref steps that are orphans of column j
print("page:  " + " ".join(f"j{j:02d}" for j in cols))
for x in range(16):
    ys = {y for y, _ in refs[x]}
    if not ys: continue
    row = []
    for j in cols:
        ok = sum(1 for y in ys if y in orph[j]); row.append(f"{ok}/{len(ys)}".rjust(3))
    print(f"p{x:2d}:  " + " ".join(row))
