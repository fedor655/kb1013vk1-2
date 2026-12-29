# MITM with larger flip budgets: left = perms of free left pairs x flips<=FL among left weak; right similarly.
# usage: crcmitm2.py bits mins LO HI FL FR fixL fixR   (fixL/fixR: "p:j,..." of fixed pages)
import sys, zlib, hashlib, itertools, numpy as np
bits = np.load(sys.argv[1]).astype(np.int32); mins = np.load(sys.argv[2]).astype(float)
LO, HI, FL, FR = float(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6])
fixL = {int(a): int(b) for a, b in (kv.split(":") for kv in sys.argv[7].split(",") if kv)}
fixR = {int(a): int(b) for a, b in (kv.split(":") for kv in sys.argv[8].split(",") if kv)}
FILL = 0x80; TARGET = 0xCB820C32; SHA = "7e94fc255f32db725d5aa9e196088e490c1a1443"; N = 0x740
COL = np.zeros((30, 64), np.uint8)
for g in range(8): COL[:, :63] |= (bits[:, 30 * g:30 * g + 30].T << g).astype(np.uint8)
COL[:, 63] = FILL
Z = zlib.crc32(bytes(N))
def L(buf): return zlib.crc32(bytes(buf)) ^ Z
contrib = {(j, p): L(bytes(p * 64) + COL[j].tobytes() + bytes(N - (p + 1) * 64)) for j in range(30) for p in range(29)}
BV = {}
def bitvec(p, pl, g):
    k = (p, pl, g)
    if k not in BV:
        buf = bytearray(N); buf[p * 64 + pl] = 1 << g; BV[k] = L(buf)
    return BV[k]
weak = [(int(r), int(c)) for r, c in np.argwhere((mins >= LO) & (mins < HI)) if c % 30 != 16]
pairsL = [(1, 0), (2, 3), (5, 4), (6, 7), (9, 8), (10, 11), (13, 12), (14, 15)]
pairsR = [(18, 17), (19, 20), (23, 22), (24, 25), (27, 26), (28, 29)]
colsL = {c for pp in pairsL for c in pp}
wL = [w for w in weak if w[1] % 30 in colsL]; wR = [w for w in weak if w[1] % 30 not in colsL]
T = TARGET ^ Z
def side(pairs, kpages, fixed, wcells, maxf, extra=None):
    fixed_cols = set(fixed.values())
    free = [pp for pp in pairs if pp[0] not in fixed_cols]
    ks = [k for k in kpages if 2 * k not in fixed]
    out = {}
    for perm in itertools.permutations(free):
        m = dict(fixed)
        if extra: m.update(extra)
        for k, (s2, s1) in zip(ks, perm): m[2 * k], m[2 * k + 1] = s2, s1
        x = 0
        for p, j in m.items(): x ^= contrib[j, p]
        inv = {j: p for p, j in m.items()}
        vecs = [(bitvec(inv[c % 30], r, c // 30), (r, c)) for r, c in wcells if c % 30 in inv]
        for nf in range(maxf + 1):
            for comb in itertools.combinations(vecs, nf):
                v = x
                for vv, _ in comb: v ^= vv
                out.setdefault(v, []).append((m, tuple(c for _, c in comb)))
    return out
left = side(pairsL, range(8), fixL, wL, FL)
right = side(pairsR, range(8, 14), fixR, wR, FR, extra={28: 21})
print("weak L/R", len(wL), len(wR), " table sizes", len(left), len(right))
hits = 0
for vr, lst in right.items():
    need = T ^ vr
    if need in left:
        for mL, fL in left[need]:
            for mR, fR in lst:
                m = {**mL, **mR}
                img = bytearray(b"".join(COL[m[p]].tobytes() for p in range(29)))
                inv = {j: p for p, j in m.items()}
                for r, c in fL + fR: img[inv[c % 30] * 64 + r] ^= 1 << (c // 30)
                ok = hashlib.sha1(img).hexdigest() == SHA; hits += 1
                if ok or hits <= 5:
                    print(f"CRC hit flips={fL + fR} SHA1 {'MATCH !!!' if ok else 'no'}")
                    print("   map:", " ".join(f"{p}:j{m[p]}" for p in range(29)))
                if ok:
                    open(sys.argv[1].replace(".npy", "_IMAGE.bin"), "wb").write(img)
print("CRC hits:", hits)
