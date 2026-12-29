# Improved cross-reference scoring: log-likelihood of target steps being entry points, relative to base rate,
# plus RTN reachability for subroutine targets.
import sys, math, numpy as np
sys.path.insert(0, sys.argv[2])
from sm5a_emu import lfsr_next, disasm
b = np.load(sys.argv[1]).astype(np.int32)
B = np.zeros((64, 30), np.int32)
for g in range(8):
    B[:63, :] |= b[:, 30 * g:30 * g + 30] << g
order = [0]
for _ in range(62): order.append(lfsr_next(order[-1]))
prev = {order[(i + 1) % 63]: order[i] for i in range(63)}
nxt = {order[i]: order[(i + 1) % 63] for i in range(63)}
def decode(j):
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
SKIPPERS = ("TM", "TC", "TAM", "TABL", "TIS", "TAL", "TF1", "TF4", "TB", "TA0", "EXCI", "EXCD", "ADX", "ADDC", "INCB", "DECB", "LAX", "RTNS", "SKIP")
def reach_rtn(j, y, limit=200):
    c = code[j]; seen = set(); st = [y]
    while st:
        s = st.pop()
        if s in seen: continue
        seen.add(s)
        op, t, isp = c[s]
        if isp: return False if s == y else None
        if t in ("RTN", "RTNS"): return True
        n = nxt[s]
        if op in (0x5e, 0x5f): n = nxt[n]
        if t.startswith("TR "): st.append(int(t.split()[1], 16))
        elif t.startswith("TRS"): st.append(n)   # treat in-sub TRS as unknown -> continue
        else: st.append(n)
        if t.split()[0] in SKIPPERS:
            n2 = nxt[n]
            if code[j][n][0] in (0x5e, 0x5f): n2 = nxt[n2]
            st.append(n2)
    return False
refs = []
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
def entry_like(j, y):
    c = code[j]
    if c[y][2]: return None
    if y == 0: return True
    pt = c[prev[y]][1]
    return pt in ("RTN", "RTNS") or pt.startswith("TR ")
base = {}
for j in cols:
    e = [entry_like(j, y) for y in order]
    e2 = [x for x in e if x is not None]
    base[j] = (sum(e2) / len(e2), 1 - len(e2) / 63)
def llr(j, p):
    rs = [r for r in refs if r[3] == p]
    tot = 0.0
    for y in sorted(set(r[4] for r in rs)):
        kinds = set(r[2] for r in rs if r[4] == y)
        e = entry_like(j, y)
        be, bp = base[j]
        if e is None: tot += math.log(0.02 / max(bp, 0.02)); continue
        tot += math.log(0.75 / max(be, 0.05)) if e else math.log(0.25 / max(1 - be, 0.05))
        if "TRS" in kinds and p != 16 or (p == 16):
            rr = reach_rtn(j, y)
            tot += math.log(0.95 / 0.5) if rr else math.log(0.05 / 0.5)
    return tot
pages = sorted(set(r[3] for r in refs))
for p in pages:
    rs = [r for r in refs if r[3] == p]
    ys = sorted(set(r[4] for r in rs))
    sc = {j: llr(j, p) for j in cols}
    best = sorted(sc, key=lambda j: -sc[j])[:6]
    print(f"page {p:2d}: {len(rs):3d} refs, steps {','.join(f'{y:02X}' for y in ys[:12])}{'…' if len(ys) > 12 else ''} | " + ", ".join(f"j{j}:{sc[j]:.1f}" for j in best))
