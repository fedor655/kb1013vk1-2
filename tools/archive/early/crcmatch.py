# Find the page->column map whose 0x740-byte image matches MAME's CRC32 (cb820c32), via CRC linearity
# and meet-in-the-middle over pair permutations.  usage: crcmatch.py bits [fill]
import sys, zlib, itertools, numpy as np
b = np.load(sys.argv[1]).astype(np.int32)
FILL = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0x00
TARGET = 0xCB820C32
N = 0x740
COL = np.zeros((30, 64), np.uint8)
for g in range(8): COL[:, :63] |= (b[:, 30 * g:30 * g + 30].T << g).astype(np.uint8)
COL[:, 63] = FILL
Z = zlib.crc32(bytes(N))
def L(buf): return zlib.crc32(bytes(buf)) ^ Z
contrib = {}
for j in range(30):
    for p in range(29):
        buf = bytearray(N); buf[p * 64:(p + 1) * 64] = COL[j].tobytes(); contrib[j, p] = L(buf)
T = TARGET ^ Z
pairs_L = [(1, 0), (2, 3), (5, 4), (6, 7), (9, 8), (10, 11), (13, 12), (14, 15)]   # (S2, S1)
pairs_R = [(18, 17), (19, 20), (23, 22), (24, 25), (27, 26), (28, 29)]
found = 0
for pol in (0, 1):                     # pol 0: S2 chain -> even page; 1: S2 -> odd page
    def pc(pair, k):
        s2, s1 = pair
        return (contrib[s2, 2 * k] ^ contrib[s1, 2 * k + 1]) if pol == 0 else (contrib[s1, 2 * k] ^ contrib[s2, 2 * k + 1])
    left = {}
    for perm in itertools.permutations(range(8)):
        x = 0
        for k, i in enumerate(perm): x ^= pc(pairs_L[i], k)
        left.setdefault(x, []).append(perm)
    for single28 in (21,):
        base = contrib[single28, 28]
        for perm in itertools.permutations(range(6)):
            x = base
            for k, i in enumerate(perm): x ^= pc(pairs_R[i], 8 + k)
            need = T ^ x
            if need in left:
                for lp in left[need]:
                    found += 1
                    m = {}
                    for k, i in enumerate(lp): s2, s1 = pairs_L[i]; m[2*k], m[2*k+1] = (s2, s1) if pol == 0 else (s1, s2)
                    for k, i in enumerate(perm): s2, s1 = pairs_R[i]; m[16+2*k], m[17+2*k] = (s2, s1) if pol == 0 else (s1, s2)
                    m[28] = single28
                    print(f"MATCH pol={pol} fill={FILL:02X}:", " ".join(f"{p}:j{m[p]}" for p in range(29)))
print("matches:", found)
