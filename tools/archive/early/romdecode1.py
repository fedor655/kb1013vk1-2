# ROM decode search, stage 1: polarity, bit order, row order (row order via 0x5E/0x5F operand checks)
import sys, numpy as np
from collections import Counter
b = np.load(sys.argv[1]).astype(np.uint8)          # 63 x 240, 1 = transistor
R, C = b.shape
JS = [j for j in range(30) if j != 16]               # 29 data columns per bit group

def nxt(pl):
    feed = 0 if ((pl >> 1 ^ pl) & 1) else 0x20
    return feed | (pl >> 1 & 0x1f)

seq = [0]
for _ in range(62): seq.append(nxt(seq[-1]))
assert len(set(seq)) == 63 and 0x3f not in seq

def bytes_of(pol, border):
    # returns array [row, jindex] -> byte
    out = np.zeros((R, len(JS)), np.int32)
    for gi in range(8):
        bit = gi if border == 0 else 7 - gi
        for k, j in enumerate(JS):
            v = b[:, 30 * gi + j]
            if pol: v = 1 - v
            out[:, k] |= v.astype(np.int32) << bit
    return out

for pol in (0, 1):
    for border in (0, 1):
        B = bytes_of(pol, border)
        h = Counter(B.ravel().tolist())
        cls = Counter()
        for v, n in h.items():
            if v >= 0xc0: cls['TRS'] += n
            elif v >= 0x80: cls['TR'] += n
            elif v >= 0x70: cls['SSR'] += n
            elif v >= 0x60: cls['6x'] += n
            elif v >= 0x50: cls['5x'] += n
            elif v >= 0x40: cls['LB'] += n
            elif v >= 0x30: cls['ADX'] += n
            elif v >= 0x20: cls['LAX'] += n
            elif v >= 0x10: cls['1x'] += n
            else: cls['0x'] += n
        print(f"pol={pol} bitorder={border}: 5E={h[0x5e]} 5F={h[0x5f]} 00={h[0]} FF={h[255]}", dict(cls))
