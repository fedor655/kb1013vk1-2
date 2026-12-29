# Fixed page map: solve CRC32 linear system over a chosen weak set + optional extra cells, check SHA1 on whole coset.
# usage: crcfix1.py bits mins mapfile LO HI FILL [extra_mode] [part npart]
#   extra_mode: none | all1 (one extra arbitrary cell outside weak set, weak set limited) | list:<file>
import sys, zlib, hashlib, numpy as np, time
bits = np.load(sys.argv[1]).astype(np.int32); mins = np.load(sys.argv[2]).astype(float)
mp = {0: 1, 1: 0, 16: 28, 17: 29, 18: 27, 19: 26, 28: 21}
for kv in open(sys.argv[3]).read().strip().split(","): p, j = kv.split(":"); mp[int(p)] = int(j)
assert sorted(mp) == list(range(29)) and len(set(mp.values())) == 29, mp
LO, HI, FILL = float(sys.argv[4]), float(sys.argv[5]), int(sys.argv[6], 0)
EXTRA = sys.argv[7] if len(sys.argv) > 7 else "none"
PART, NPART = (int(sys.argv[8]), int(sys.argv[9])) if len(sys.argv) > 9 else (0, 1)
TARGET = 0xCB820C32; SHA = bytes.fromhex("7e94fc255f32db725d5aa9e196088e490c1a1443"); N = 0x740
COL = np.zeros((30, 64), np.uint8)
for g in range(8): COL[:, :63] |= (bits[:, 30 * g:30 * g + 30].T << g).astype(np.uint8)
COL[:, 63] = FILL
inv = {j: p for p, j in mp.items()}
base = bytearray(b"".join(COL[mp[p]].tobytes() for p in range(29)))
Z = zlib.crc32(bytes(N))
S = zlib.crc32(bytes(base)) ^ TARGET          # syndrome: XOR of flip vectors must equal this
def vec(a, g):
    buf = bytearray(N); buf[a] = 1 << g; return zlib.crc32(bytes(buf)) ^ Z
def cell_addr(r, c): return inv[c % 30] * 64 + r, 1 << (c // 30)
weak = [(int(r), int(c)) for r, c in np.argwhere((mins >= LO) & (mins < HI)) if c % 30 != 16]
wcells = [cell_addr(r, c) + (vec(*cell_addr(r, c)[:1], c // 30),) for r, c in weak]
print(f"weak {len(weak)}  base crc {zlib.crc32(bytes(base)):08X}", flush=True)
def solve(target, cells):
    basis = {}; null = []
    for i, (_, _, v) in enumerate(cells):
        mk = 1 << i
        while v:
            h = v.bit_length() - 1
            if h in basis: v ^= basis[h][0]; mk ^= basis[h][1]
            else: basis[h] = (v, mk); break
        if not v: null.append(mk)
    s = target; sol = 0
    while s:
        h = s.bit_length() - 1
        if h not in basis: return None, null
        s ^= basis[h][0]; sol ^= basis[h][1]
    return sol, null
def enum(img0, cells, sol, null, tag):
    img = bytearray(img0)
    tog = lambda mk: [(cells[i][0], cells[i][1]) for i in range(len(cells)) if mk >> i & 1]
    for a, b in tog(sol): img[a] ^= b
    nt = [tog(m) for m in null]; cur = sol; sha1 = hashlib.sha1; hits = 0
    for k in range(1 << len(null)):
        if k:
            b = (k & -k).bit_length() - 1
            for a, bb in nt[b]: img[a] ^= bb
            cur ^= null[b]
        if sha1(img).digest() == SHA:
            fl = [i for i in range(len(cells)) if cur >> i & 1]
            print("MATCH", tag, "flips", fl, flush=True); open(sys.argv[1] + "_IMAGE.bin", "wb").write(img); hits += 1
    return 1 << len(null), hits
t0 = time.time(); tot = 0
if EXTRA == "none":
    sol, null = solve(S, wcells)
    print("null dim", len(null), "solvable", sol is not None, flush=True)
    if sol is not None: n, h = enum(base, wcells, sol, null, "weak-only"); tot += n
else:
    # one extra arbitrary cell anywhere (not in weak set)
    wset = set(weak); idx = 0
    for r in range(63):
        for c in range(240):
            if c % 30 == 16 or (r, c) in wset: continue
            idx += 1
            if idx % NPART != PART: continue
            a, b = cell_addr(r, c); v = vec(a, c // 30)
            sol, null = solve(S ^ v, wcells)
            if sol is None: continue
            img = bytearray(base); img[a] ^= b
            n, h = enum(img, wcells, sol, null, f"extra r{r:02X} c{c}"); tot += n
print(f"done candidates {tot} time {time.time() - t0:.0f}s", flush=True)
