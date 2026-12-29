# Fixed map. Free set F (any subset) + up to NX arbitrary extra flipped cells anywhere.
# Uses residuals modulo span(F): need q(e1)^q(e2)^q(e3) == res(S). Then SHA1-verify.
# usage: crcx.py bits mapfile free_cells NX [fill]
import sys, zlib, hashlib, numpy as np, time, collections
bits = np.load(sys.argv[1]).astype(np.int32)
mp = {0: 1, 1: 0, 16: 28, 17: 29, 18: 27, 19: 26, 28: 21}
for kv in open(sys.argv[2]).read().strip().split(","): p, j = kv.split(":"); mp[int(p)] = int(j)
free = [] if sys.argv[3] == "-" else [(int(a, 16), int(b)) for a, b in (s.split(":") for s in sys.argv[3].split(","))]
NX = int(sys.argv[4]); FILL = int(sys.argv[5], 0) if len(sys.argv) > 5 else 0x80
PART, NPART = (int(sys.argv[6]), int(sys.argv[7])) if len(sys.argv) > 7 else (0, 1)
TARGET = 0xCB820C32; SHA = bytes.fromhex("7e94fc255f32db725d5aa9e196088e490c1a1443"); N = 0x740
COL = np.zeros((30, 64), np.uint8)
for g in range(8): COL[:, :63] |= (bits[:, 30 * g:30 * g + 30].T << g).astype(np.uint8)
COL[:, 63] = FILL
inv = {j: p for p, j in mp.items()}
base = bytearray(b"".join(COL[mp[p]].tobytes() for p in range(29)))
Z = zlib.crc32(bytes(N)); S = zlib.crc32(bytes(base)) ^ TARGET
def addr(r, c): return inv[c % 30] * 64 + r, 1 << (c // 30)
def vec(r, c):
    a, b = addr(r, c); buf = bytearray(N); buf[a] = b; return zlib.crc32(bytes(buf)) ^ Z
fv = [vec(r, c) for r, c in free]
FILLFREE = len(sys.argv) > 8 and sys.argv[8] == "fillfree"
nf_real = len(fv)
if FILLFREE:
    for g in range(8):
        v = 0
        for p in range(29):
            buf = bytearray(N); buf[p * 64 + 63] = 1 << g; v ^= zlib.crc32(bytes(buf)) ^ Z
        fv.append(v)
basis = {}; null = []
for i, v in enumerate(fv):
    mk = 1 << i
    while v:
        h = v.bit_length() - 1
        if h in basis: v ^= basis[h][0]; mk ^= basis[h][1]
        else: basis[h] = (v, mk); break
    if not v: null.append(mk)
def res(v):
    mk = 0
    while True:
        hs = [h for h in basis if v >> h & 1]
        if not hs: return v, mk
        h = max(hs); v ^= basis[h][0]; mk ^= basis[h][1]
fset = set(free)
allc = [(r, c) for r in range(63) for c in range(240) if c % 30 != 16 and (r, c) not in fset]
q = np.array([res(vec(r, c))[0] for r, c in allc], dtype=np.int64)
t, _ = res(S)
print(f"free {len(free)} rank {len(basis)} null {len(null)} cells {len(allc)} quotient bits {32 - len(basis)}", flush=True)
t0 = time.time(); checked = 0; found = 0
def check(extra):
    global checked, found
    v = S
    for k in extra: v ^= vec(*allc[k])
    rv, mk = res(v)
    if rv: return
    for z in range(1 << len(null)):
        m2 = mk
        for i in range(len(null)):
            if z >> i & 1: m2 ^= null[i]
        img = bytearray(base)
        for k in extra: a, b = addr(*allc[k]); img[a] ^= b
        for i in range(len(fv)):
            if m2 >> i & 1:
                if i < nf_real: a, b = addr(*free[i]); img[a] ^= b
                else:
                    for p in range(29): img[p * 64 + 63] ^= 1 << (i - nf_real)
        checked += 1
        if hashlib.sha1(img).digest() == SHA:
            found += 1
            print("MATCH extra", [f"r{allc[k][0]:02X}c{allc[k][1]}" for k in extra], "free flips", [f"r{free[i][0]:02X}c{free[i][1]}" if i < nf_real else f"FILLbit{i - nf_real}" for i in range(len(fv)) if m2 >> i & 1], flush=True)
            open(sys.argv[1] + f"_IMAGE_{PART}.bin", "wb").write(img)
check([])
idx = collections.defaultdict(list)
for k, v in enumerate(q.tolist()): idx[v].append(k)
if NX >= 1:
    for k in idx.get(t, []): check([k])
if NX >= 2:
    for k1, v1 in enumerate(q.tolist()):
        for k2 in idx.get(t ^ v1, []):
            if k2 > k1: check([k1, k2])
if NX >= 3:
    ql = q.tolist(); n = len(ql)
    for k1 in range(PART, n, NPART):
        t1 = t ^ ql[k1]
        for k2 in range(k1 + 1, n):
            for k3 in idx.get(t1 ^ ql[k2], ()):
                if k3 > k2: check([k1, k2, k3])
        if k1 % (2000 * NPART) == PART: print(f"  k1 {k1}/{n} checked {checked} t={time.time() - t0:.0f}s", flush=True)
print(f"done NX={NX} checked {checked} found {found} time {time.time() - t0:.0f}s", flush=True)
