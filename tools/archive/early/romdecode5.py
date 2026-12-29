# page order via long-jump targets: SSR x ; TR/TRS y -> page x (cb=0) / page 16+x? (cb=1), step y
import sys, numpy as np
sys.path.insert(0, sys.argv[2])
from sm5a_emu import lfsr_next, DATA_COLUMNS
b = np.load(sys.argv[1]).astype(np.int32)
B = np.zeros((64, 29), np.int32)                       # [pl, column k]
for g in range(8):
    for k, j in enumerate(DATA_COLUMNS): B[:63, k] |= b[:, 30 * g + j] << g
seq = [0]
for _ in range(62): seq.append(lfsr_next(seq[-1]))
# padding: trailing zeros in LFSR order per column
pad = np.zeros((64, 29), bool)
for k in range(29):
    for pl in reversed(seq):
        if B[pl, k] == 0: pad[pl, k] = True
        else: break
print("padding steps per column:", pad.sum(0).tolist())
# long transfers: SSR at step s, next executed step is lfsr_next(s) holding TR/TRS
pairs = []
for k in range(29):
    for pl in seq:
        op = B[pl, k]
        if 0x70 <= op < 0x80:
            nx = B[lfsr_next(pl), k]
            if nx >= 0x80: pairs.append((k, op & 0xf, nx & 0x3f, nx >= 0xc0))
print("SSR+TR/TRS pairs:", len(pairs))
def evaluate(page_of_k):
    k_of_page = {p: k for k, p in enumerate(page_of_k)}
    good = bad = miss = 0
    for k, x, y, call in pairs:
        kk = k_of_page.get(x)            # cb assumed 0
        if kk is None: miss += 1; continue
        if pad[y, kk] or y == 0x3f: bad += 1
        else: good += 1
    return good, bad, miss
cands = {}
for s in range(29):
    cands[f"k+{s}"] = [(k + s) % 29 for k in range(29)]
    cands[f"-k+{s}"] = [(-k + s) % 29 for k in range(29)]
res = sorted(((evaluate(v), n) for n, v in cands.items()), key=lambda t: (t[0][1], -t[0][0]))
for r, n in res[:10]: print(n, "good/bad/miss", r)
