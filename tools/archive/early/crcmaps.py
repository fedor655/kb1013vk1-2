# For many page maps: free set F (subset) + up to 2 arbitrary extra cells; SHA1 verify. Map variants generated here.
# usage: crcmaps.py bits mode part npart   (mode: single | pol | ...)
import sys, zlib, hashlib, numpy as np, time, collections, itertools
bits = np.load(sys.argv[1]).astype(np.int32); MODE = sys.argv[2]; PART, NPART = int(sys.argv[3]), int(sys.argv[4])
TARGET = 0xCB820C32; SHA = bytes.fromhex("7e94fc255f32db725d5aa9e196088e490c1a1443"); N = 0x740
FREE = [(int(a, 16), int(b)) for a, b in (s.split(":") for s in "37:206,09:17,26:113,00:0,00:6,0F:7,08:17,00:23,00:10,10:2,01:3,11:3,00:22,1D:1,27:1,01:12".split(","))]
COL = np.zeros((30, 64), np.uint8)
for g in range(8): COL[:, :63] |= (bits[:, 30 * g:30 * g + 30].T << g).astype(np.uint8)
COL[:, 63] = 0x80
COLB = [COL[j].tobytes() for j in range(30)]
Z = zlib.crc32(bytes(N))
V = np.zeros((29, 64, 8), np.int64)
for p in range(29):
    for r in range(64):
        for g in range(8):
            buf = bytearray(N); buf[p * 64 + r] = 1 << g; V[p, r, g] = zlib.crc32(bytes(buf)) ^ Z
H2 = {0: 1, 1: 0, 2: 2, 3: 3, 4: 6, 5: 7, 6: 5, 7: 4, 8: 14, 9: 15, 10: 13, 11: 12, 12: 9, 13: 8, 14: 10, 15: 11,
      16: 28, 17: 29, 18: 27, 19: 26, 20: 23, 21: 22, 22: 24, 23: 25, 24: 18, 25: 17, 26: 19, 27: 20, 28: 21}
SLOTS = [k for k in range(14)]          # page pairs 0..13 (pages 2k, 2k+1)
def variants():
    out = [("H2", dict(H2))]
    if MODE == "single":
        for k in SLOTS:                  # polarity flip of one pair
            m = dict(H2); m[2 * k], m[2 * k + 1] = H2[2 * k + 1], H2[2 * k]; out.append((f"pol{k}", m))
        for a, b in itertools.combinations(SLOTS, 2):   # swap two slots (any)
            m = dict(H2); m[2 * a], m[2 * a + 1], m[2 * b], m[2 * b + 1] = H2[2 * b], H2[2 * b + 1], H2[2 * a], H2[2 * a + 1]; out.append((f"swap{a}-{b}", m))
        for k in SLOTS:                  # j21 (page 28) swapped with one page of a pair
            for s in (0, 1):
                m = dict(H2); m[28], m[2 * k + s] = H2[2 * k + s], H2[28]; out.append((f"p28<->{2 * k + s}", m))
    elif MODE == "pol":
        for mask in range(1 << 14):
            m = dict(H2)
            for k in range(14):
                if mask >> k & 1: m[2 * k], m[2 * k + 1] = H2[2 * k + 1], H2[2 * k]
            out.append((f"polmask{mask:04X}", m))
    return out
def run(name, mp):
    inv = {j: p for p, j in mp.items()}
    base = bytearray(b"".join(COLB[mp[p]] for p in range(29)))
    S = zlib.crc32(bytes(base)) ^ TARGET
    vc = lambda r, c: int(V[inv[c % 30], r, c // 30])
    basis = {}
    for i, (r, c) in enumerate(FREE):
        v = vc(r, c); mk = 1 << i
        while v:
            h = v.bit_length() - 1
            if h in basis: v ^= basis[h][0]; mk ^= basis[h][1]
            else: basis[h] = (v, mk); break
    piv = sorted(basis, reverse=True)
    def res(v):
        mk = 0
        for h in piv:
            if v >> h & 1: v ^= basis[h][0]; mk ^= basis[h][1]
        return v, mk
    fset = set(FREE)
    cells = [(r, c) for r in range(63) for c in range(240) if c % 30 != 16 and (r, c) not in fset]
    q = [res(vc(r, c))[0] for r, c in cells]
    t, _ = res(S)
    idx = collections.defaultdict(list)
    for k, v in enumerate(q): idx[v].append(k)
    hits = 0
    def check(extra):
        nonlocal hits
        v = S
        for k in extra: v ^= vc(*cells[k])
        rv, mk = res(v)
        if rv: return
        img = bytearray(base)
        for k in extra: r, c = cells[k]; img[inv[c % 30] * 64 + r] ^= 1 << (c // 30)
        for i, (r, c) in enumerate(FREE):
            if mk >> i & 1: img[inv[c % 30] * 64 + r] ^= 1 << (c // 30)
        if hashlib.sha1(img).digest() == SHA:
            hits += 1
            print("MATCH", name, "extra", [f"r{cells[k][0]:02X}c{cells[k][1]}" for k in extra], "free", [f"r{FREE[i][0]:02X}c{FREE[i][1]}" for i in range(len(FREE)) if mk >> i & 1], flush=True)
            open(f"{sys.argv[1]}_MATCH_{name}.bin", "wb").write(img)
    check([])
    for k in idx.get(t, []): check([k])
    for k1, v1 in enumerate(q):
        for k2 in idx.get(t ^ v1, []):
            if k2 > k1: check([k1, k2])
    return hits
t0 = time.time(); vs = variants(); tot = 0
for i, (name, mp) in enumerate(vs):
    if i % NPART != PART: continue
    assert sorted(mp) == list(range(29)) and len(set(mp.values())) == 29
    tot += run(name, mp)
print(f"part {PART}: variants {len(vs[PART::NPART])} matches {tot} time {time.time() - t0:.0f}s", flush=True)
