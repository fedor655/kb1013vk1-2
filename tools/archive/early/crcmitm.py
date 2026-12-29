# MITM over all pair permutations (left 8!, right 6!) with weak-cell flips; verify by SHA1
import sys, zlib, hashlib, itertools, numpy as np
bits = np.load(sys.argv[1]).astype(np.int32); mins = np.load(sys.argv[2]).astype(float)
LO, HI = float(sys.argv[3]), float(sys.argv[4]); FL_L = int(sys.argv[5]); FL_R = int(sys.argv[6])
FILL = int(sys.argv[7], 16) if len(sys.argv) > 7 else 0x80
TARGET = 0xCB820C32; SHA = "7e94fc255f32db725d5aa9e196088e490c1a1443"; N = 0x740
COL = np.zeros((30, 64), np.uint8)
for g in range(8): COL[:, :63] |= (bits[:, 30 * g:30 * g + 30].T << g).astype(np.uint8)
COL[:, 63] = FILL
Z = zlib.crc32(bytes(N))
def L(buf): return zlib.crc32(bytes(buf)) ^ Z
contrib = {(j, p): L(bytes(p * 64) + COL[j].tobytes() + bytes(N - (p + 1) * 64)) for j in range(30) for p in range(29)}
def bitvec(p, pl, g):
    buf = bytearray(N); buf[p * 64 + pl] = 1 << g; return L(buf)
weak = [(int(r), int(c)) for r, c in np.argwhere((mins >= LO) & (mins < HI)) if c % 30 != 16]
pairsL = [(1, 0), (2, 3), (5, 4), (6, 7), (9, 8), (10, 11), (13, 12), (14, 15)]
pairsR = [(18, 17), (19, 20), (23, 22), (24, 25), (27, 26), (28, 29)]
colsL = {c for pp in pairsL for c in pp}; colsR = {c for pp in pairsR for c in pp}
wL = [w for w in weak if w[1] % 30 in colsL]; wR = [w for w in weak if w[1] % 30 in colsR or w[1] % 30 == 21]
print("weak left", len(wL), "weak right", len(wR))
T = TARGET ^ Z
def build(pol, pairs, kbase, wcells, maxf):
    out = {}
    for perm in itertools.permutations(range(len(pairs))):
        m = {}
        for k, i in enumerate(perm):
            s2, s1 = pairs[i]; e, o = (s2, s1) if pol == 0 else (s1, s2)
            m[2 * (kbase + k)] = e; m[2 * (kbase + k) + 1] = o
        if kbase == 8: m[28] = 21
        x = 0
        for p, j in m.items(): x ^= contrib[j, p]
        inv = {j: p for p, j in m.items()}
        vecs = [(bitvec(inv[c % 30], r, c // 30), (r, c)) for r, c in wcells if c % 30 in inv]
        for nf in range(maxf + 1):
            for comb in itertools.combinations(vecs, nf):
                v = x
                for vv, _ in comb: v ^= vv
                out.setdefault(v, []).append((perm, tuple(c for _, c in comb)))
    return out
hits = 0
for pol in (0, 1):
    left = build(pol, pairsL, 0, wL, FL_L)
    print("pol", pol, "left table", len(left))
    right = build(pol, pairsR, 8, wR, FL_R)
    for vr, lst in right.items():
        need = T ^ vr
        if need in left:
            for permL, flL in left[need]:
                for permR, flR in lst:
                    m = {}
                    for k, i in enumerate(permL):
                        s2, s1 = pairsL[i]; m[2 * k], m[2 * k + 1] = (s2, s1) if pol == 0 else (s1, s2)
                    for k, i in enumerate(permR):
                        s2, s1 = pairsR[i]; m[16 + 2 * k], m[17 + 2 * k] = (s2, s1) if pol == 0 else (s1, s2)
                    m[28] = 21
                    img = bytearray(b"".join(COL[m[p]].tobytes() for p in range(29)))
                    inv = {j: p for p, j in m.items()}
                    for r, c in flL + flR: img[inv[c % 30] * 64 + r] ^= 1 << (c // 30)
                    ok = hashlib.sha1(img).hexdigest() == SHA
                    hits += 1
                    print(f"CRC hit pol={pol} flips={flL + flR} SHA1 {'MATCH' if ok else 'no'}")
                    print("   map:", " ".join(f"{p}:j{m[p]}" for p in range(29)))
                    if ok: open(sys.argv[1].replace(".npy", "_IMAGE.bin"), "wb").write(img)
print("total CRC hits:", hits)
