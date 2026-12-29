# stage 2: row order. score = 0x5E followed by 00/04, 0x5F followed by a valid RAM address
import sys, numpy as np
b = np.load(sys.argv[1]).astype(np.int32)
R = 63; JS = [j for j in range(30) if j != 16]
B = np.zeros((R, 29), np.int32)
for g in range(8):
    for k, j in enumerate(JS): B[:, k] |= b[:, 30 * g + j] << g

def nxt(pl):
    return (0 if ((pl >> 1 ^ pl) & 1) else 0x20) | (pl >> 1 & 0x1f)
seq = [0]
for _ in range(62): seq.append(nxt(seq[-1]))
pos = {pl: i for i, pl in enumerate(seq)}

def score(pl_of_row):
    row_of_pl = {pl: r for r, pl in enumerate(pl_of_row)}
    ok5e = n5e = ok5f = n5f = 0
    for r in range(R):
        pl = pl_of_row[r]; rn = row_of_pl.get(nxt(pl))
        if rn is None: continue
        for k in range(29):
            v = B[r, k]
            if v == 0x5e:
                n5e += 1; ok5e += B[rn, k] in (0, 4)
            elif v == 0x5f:
                n5f += 1; p = B[rn, k]; ok5f += ((p & 0xf) <= 0xc and ((p & 0x7f) >> 4) <= 4)
    return ok5e, n5e, ok5f, n5f

cands = {}
for off in range(63):
    for d in (1, -1):
        cands[f"lfsr off={off} dir={d}"] = [seq[(off + d * r) % 63] for r in range(R)]
cands["binary r"] = list(range(63))
cands["binary 62-r"] = [62 - r for r in range(63)]
res = sorted(((score(v), k) for k, v in cands.items()), key=lambda t: -(t[0][0] + t[0][2]))
for s, k in res[:8]: print(k, "5E ok %d/%d, 5F ok %d/%d" % s)
print("binary:", [ (k, score(cands[k])) for k in ("binary r", "binary 62-r")])
