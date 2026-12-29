# merge coverage json files; list unexecuted non-zero bytes per page; check FREE cells
import sys, json, glob, numpy as np
sys.path.insert(0, sys.argv[2])
from sm5a_emu import lfsr_next, disasm
b = np.load(sys.argv[1]).astype(np.int32)
pm = {0: 1, 1: 0, 16: 28, 17: 29, 18: 27, 19: 26, 28: 21}
for kv in open(sys.argv[3]).read().strip().split(","): p, j = kv.split(":"); pm[int(p)] = int(j)
cov = set(); par = set()
for f in glob.glob(sys.argv[4] + "/*.json"):
    d = json.load(open(f)); cov |= set(d["cov"]); par |= set(d.get("par", []))
def byte(p, r): return sum(int(b[r, 30 * g + pm[p]]) << g for g in range(8)) if r < 63 else 0x80
# order of PL along the LFSR chain
order = [0]
while len(order) < 63:
    order.append(lfsr_next(order[-1]))
tot = nz = cnt = 0; unexec = {}
for p in range(29):
    for r in range(63):
        a = p * 64 + r; v = byte(p, r)
        if v == 0 or a in par: continue
        nz += 1
        if a in cov: cnt += 1
        else: unexec.setdefault(p, []).append(r)
print(f"non-zero op bytes {nz}, executed {cnt} ({100 * cnt / nz:.1f}%)")
for p in sorted(unexec):
    rs = sorted(unexec[p], key=order.index)
    print(f" page {p:2d} (j{pm[p]:2d}) unexec {len(rs):2d}:", " ".join(f"{r:02X}:{disasm(byte(p, r))}" for r in rs))
FREE = "37:206,09:17,26:113,00:0,00:6,0F:7,08:17,00:23,00:10,10:2,01:3,11:3,00:22,1D:1,27:1,01:12"
inv = {j: p for p, j in pm.items()}
print("FREE cells:")
for it in FREE.split(","):
    r, c = it.split(":"); r = int(r, 16); c = int(c); g, j = c // 30, c % 30
    if j not in inv: print(f"  r{r:02X} c{c} j{j} (no page)"); continue
    p = inv[j]; a = p * 64 + r; v = byte(p, r); w = v ^ (1 << g)
    st = "PARAM" if a in par else ("EXEC" if a in cov else "unexec")
    print(f"  r{r:02X} c{c:3d} bit{g} p{p:2d}:{r:02X} {st:6s} now {v:02X} {disasm(v, 0):8s} flip {w:02X} {disasm(w, 0)}")
