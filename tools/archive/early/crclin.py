# Exact search: for every page map (left 6! x right 4!), solve CRC32 linear system over weak cells,
# enumerate the whole solution coset (Gray code) and check SHA1.
# usage: crclin.py bits mins LO HI FILL PART NPART [maxnull]
import sys, zlib, hashlib, itertools, numpy as np, time
bits = np.load(sys.argv[1]).astype(np.int32); mins = np.load(sys.argv[2]).astype(float)
LO, HI, FILL = float(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5], 0)
PART, NPART = int(sys.argv[6]), int(sys.argv[7]); MAXNULL = int(sys.argv[8]) if len(sys.argv) > 8 else 22
TARGET = 0xCB820C32; SHA = bytes.fromhex("7e94fc255f32db725d5aa9e196088e490c1a1443"); N = 0x740
COL = np.zeros((30, 64), np.uint8)
for g in range(8): COL[:, :63] |= (bits[:, 30 * g:30 * g + 30].T << g).astype(np.uint8)
COL[:, 63] = FILL
COLB = [COL[j].tobytes() for j in range(30)]
Z = zlib.crc32(bytes(N))
def L(buf): return zlib.crc32(bytes(buf)) ^ Z
contrib = {(j, p): L(bytes(p * 64) + COLB[j] + bytes(N - (p + 1) * 64)) for j in range(30) for p in range(29)}
BV = {}
def bv(a, g):
    if (a, g) not in BV:
        buf = bytearray(N); buf[a] = 1 << g; BV[a, g] = L(buf)
    return BV[a, g]
weak = [(int(r), int(c)) for r, c in np.argwhere((mins >= LO) & (mins < HI)) if c % 30 != 16]
FIX = {0: 1, 1: 0, 10: 10, 11: 11, 16: 28, 17: 29, 18: 27, 19: 26, 28: 21}
pairsL = [(2, 3), (5, 4), (6, 7), (9, 8), (13, 12), (14, 15)]; slotsL = [1, 2, 3, 4, 6, 7]
pairsR = [(18, 17), (19, 20), (23, 22), (24, 25)]; slotsR = [10, 11, 12, 13]
T = TARGET ^ Z
permsL = [p for i, p in enumerate(itertools.permutations(range(6))) if i % NPART == PART]
permsR = list(itertools.permutations(range(4)))
nmap = nsol = ncand = 0; t0 = time.time(); found = []
for pl in permsL:
    for pr in permsR:
        m = dict(FIX)
        for i, k in enumerate(pl): m[2 * slotsL[k]], m[2 * slotsL[k] + 1] = pairsL[i]
        for i, k in enumerate(pr): m[2 * slotsR[k]], m[2 * slotsR[k] + 1] = pairsR[i]
        inv = {j: p for p, j in m.items()}
        x = 0
        for p in range(29): x ^= contrib[m[p], p]
        S = T ^ x
        cells = [(inv[c % 30] * 64 + r, 1 << (c // 30), bv(inv[c % 30] * 64 + r, c // 30)) for r, c in weak]
        basis = {}; null = []
        for i, (_, _, v) in enumerate(cells):
            mk = 1 << i
            while v:
                h = v.bit_length() - 1
                if h in basis: v ^= basis[h][0]; mk ^= basis[h][1]
                else: basis[h] = (v, mk); break
            if not v: null.append(mk)
        nmap += 1
        s = S; sol = 0
        while s:
            h = s.bit_length() - 1
            if h not in basis: sol = None; break
            s ^= basis[h][0]; sol ^= basis[h][1]
        if sol is None: continue
        nsol += 1
        if len(null) > MAXNULL: null = null[:MAXNULL]
        tog = lambda mk: [(cells[i][0], cells[i][1]) for i in range(len(cells)) if mk >> i & 1]
        img = bytearray(b"".join(COLB[m[p]] for p in range(29)))
        for a, b_ in tog(sol): img[a] ^= b_
        ntog = [tog(mk) for mk in null]; cur = sol
        sha1 = hashlib.sha1
        for k in range(1 << len(null)):
            if k:
                b = (k & -k).bit_length() - 1
                for a, b_ in ntog[b]: img[a] ^= b_
                cur ^= null[b]
            if sha1(img).digest() == SHA:
                flips = [weak[i] for i in range(len(weak)) if cur >> i & 1]
                print("MATCH map", {p: m[p] for p in range(29)}, "flips", flips, flush=True)
                open(f"{sys.argv[1]}_MATCH_{PART}.bin", "wb").write(img); found.append(m)
        ncand += 1 << len(null)
print(f"part {PART}: weak {len(weak)} maps {nmap} solvable {nsol} candidates {ncand} matches {len(found)} time {time.time() - t0:.0f}s", flush=True)
