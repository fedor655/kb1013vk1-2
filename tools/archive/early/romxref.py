# Cross-reference analysis: collect long calls/jumps (SSR x ; TRS/TR y) and short TRS y (page 16),
# score each (page, column) by how "entry-like" the target step looks in that column.
import sys, numpy as np
sys.path.insert(0, sys.argv[2])
from sm5a_emu import lfsr_next, DATA_COLUMNS, disasm
b = np.load(sys.argv[1]).astype(np.int32)
B = np.zeros((64, 30), np.int32)
for g in range(8):
    B[:63, :] |= b[:, 30 * g:30 * g + 30] << g
order = [0]
for _ in range(62): order.append(lfsr_next(order[-1]))
prev = {order[(i + 1) % 63]: order[i] for i in range(63)}
def decode(j):
    """list of (step, op, text, is_param)"""
    out = {}; pl = 0; i = 0
    while i < 63:
        op = int(B[pl, j]); nx = lfsr_next(pl)
        if op in (0x5e, 0x5f):
            p = int(B[nx, j]); out[pl] = (op, disasm(op, p), False); out[nx] = (p, "(param)", True); nx = lfsr_next(nx); i += 2
        else:
            out[pl] = (op, disasm(op), False); i += 1
        pl = nx
    return out
cols = [j for j in range(30) if j != 16]
code = {j: decode(j) for j in cols}
refs = []   # (src_col, src_step, kind, target_page or None(=16 short), step, cb_toggle)
for j in cols:
    c = code[j]
    for s in order:
        op, t, isp = c[s]
        if isp: continue
        ps = prev[s]; pop, pt, pisp = c[ps]
        if t.startswith("TRS") or t.startswith("TR "):
            y = int(t.split()[1], 16)
            if pt.startswith("SSR") and not pisp:
                x = int(pt.split()[1], 16)
                cbt = c[prev[ps]][1] == "COMCB"
                refs.append((j, s, t.split()[0], x + (16 if cbt else 0), y))
            elif t.startswith("TRS"):
                refs.append((j, s, "TRS", 16, y))
def entry_score(j, y):
    c = code[j]
    op, t, isp = c[y]
    if isp: return -2
    if y == 0: return 1
    pt = c[prev[y]][1]
    if pt in ("RTN", "RTNS") or pt.startswith("TR ") : return 1
    return 0
pages = sorted(set(r[3] for r in refs))
print("refs:", len(refs))
for p in pages:
    rs = [r for r in refs if r[3] == p]
    ys = sorted(set(r[4] for r in rs))
    sc = {j: sum(entry_score(j, y) for y in ys) for j in cols}
    best = sorted(sc, key=lambda j: -sc[j])[:5]
    print(f"page {p:2d}: {len(rs):3d} refs, {len(ys):2d} distinct steps | best cols " + ", ".join(f"j{j}:{sc[j]}" for j in best) + f"   (max {len(ys)})")
