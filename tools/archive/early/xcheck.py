"""xcheck.py <snap.npz> net:bit[:inv] ... : agreement of nets with the IR byte per sub-phase (sp1-5: byte of the
previous fetch, sp6: this fetch's byte); inv=1 compares with NOT byte"""
import sys
import numpy as np
z = np.load(sys.argv[1])
snaps, nets = z["snaps"], z["nets"]; keys = [str(k) for k in z["reckeys"]]; rec = z["rec"]
byte = rec[:, keys.index("byte")].astype(int)
idx = {int(n): i for i, n in enumerate(nets)}
for a in sys.argv[2:]:
    p = a.split(":"); n, b = int(p[0]), int(p[1]); inv = int(p[2]) if len(p) > 2 else 0
    if n not in idx: print(f"{a}: not in snapshot"); continue
    s = snaps[:, :, idx[n]]
    e6 = ((byte >> b) & 1) ^ inv; en = np.roll(e6, 1)
    r = [f"{((s[1:, j] == (e6 if j == 5 else en)[1:]).mean()):.2f}" for j in range(6)]
    print(f"net {n} bit {b}{' inv' if inv else ''}: " + " ".join(r))
