# CRC32 match with bit-error correction among weak cells, over a constrained mapping space
import sys, zlib, itertools, numpy as np
bits = np.load(sys.argv[1]).astype(np.int32); mins = np.load(sys.argv[2]).astype(float)
LO, HI = float(sys.argv[3]), float(sys.argv[4]); MAXF = int(sys.argv[5]) if len(sys.argv) > 5 else 4
FILL = 0x80; TARGET = 0xCB820C32; N = 0x740
COL = np.zeros((30, 64), np.uint8)
for g in range(8): COL[:, :63] |= (bits[:, 30 * g:30 * g + 30].T << g).astype(np.uint8)
COL[:, 63] = FILL
Z = zlib.crc32(bytes(N))
def L(buf): return zlib.crc32(bytes(buf)) ^ Z
contrib = {}
for j in range(30):
    for p in range(29):
        buf = bytearray(N); buf[p * 64:(p + 1) * 64] = COL[j].tobytes(); contrib[j, p] = L(buf)
BITV = {}
def bitvec(p, pl, g):
    k = (p, pl, g)
    if k not in BITV:
        buf = bytearray(N); buf[p * 64 + pl] = 1 << g; BITV[k] = L(buf)
    return BITV[k]
weak = [(int(r), int(c)) for r, c in np.argwhere((mins >= LO) & (mins < HI)) if c % 30 != 16]
print("weak cells:", len(weak))
T = TARGET ^ Z
fixed = {0: 1, 1: 0, 10: 10, 11: 11, 12: 13, 13: 12, 16: 28, 17: 29, 18: 27, 19: 26, 28: 21}
if len(sys.argv) > 6 and sys.argv[6] == "loose": fixed = {16: 28, 17: 29, 18: 27, 19: 26, 28: 21}
pairsL = [(1, 0), (2, 3), (5, 4), (6, 7), (9, 8), (10, 11), (13, 12), (14, 15)]
pairsR = [(18, 17), (19, 20), (23, 22), (24, 25), (27, 26), (28, 29)]
fixed_cols = set(fixed.values())
freeL = [pp for pp in pairsL if pp[0] not in fixed_cols]; freeR = [pp for pp in pairsR if pp[0] not in fixed_cols]
kL = [k for k in range(8) if 2 * k not in fixed]; kR = [k for k in range(8, 14) if 2 * k not in fixed]
print("free left pairs", freeL, "page-pairs", kL, "| free right", freeR, kR)
base = 0
for p, j in fixed.items(): base ^= contrib[j, p]
nmap = 0; hits = []
for pl_ in itertools.permutations(freeL):
    for pr_ in itertools.permutations(freeR):
        m = dict(fixed)
        for k, (s2, s1) in zip(kL, pl_): m[2 * k], m[2 * k + 1] = s2, s1
        for k, (s2, s1) in zip(kR, pr_): m[2 * k], m[2 * k + 1] = s2, s1
        x = base
        for k, (s2, s1) in zip(kL, pl_): x ^= contrib[s2, 2 * k] ^ contrib[s1, 2 * k + 1]
        for k, (s2, s1) in zip(kR, pr_): x ^= contrib[s2, 2 * k] ^ contrib[s1, 2 * k + 1]
        s = x ^ T; nmap += 1
        if s == 0: hits.append((0, m, ())); continue
        inv = {j: p for p, j in m.items()}
        vecs = [(bitvec(inv[c % 30], r, c // 30), (r, c)) for r, c in weak if (c % 30) in inv]
        half = {0: ()}
        for i, (v, cell) in enumerate(vecs):
            half.setdefault(v, (cell,))
        if MAXF >= 2:
            for (v1, c1), (v2, c2) in itertools.combinations(vecs, 2): half.setdefault(v1 ^ v2, (c1, c2))
        for v, cells in list(half.items()):
            if (s ^ v) in half:
                fl = tuple(sorted(set(cells) | set(half[s ^ v])))
                hits.append((len(fl), m, fl)); break
print("mappings tried:", nmap, " hits:", len(hits))
for nf, m, fl in sorted(hits, key=lambda h: h[0])[:10]:
    print(f"flips {nf}: {fl}")
    print("   map:", " ".join(f"{p}:j{m[p]}" for p in range(29)))
