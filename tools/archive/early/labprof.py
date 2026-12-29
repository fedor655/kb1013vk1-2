"""labprof.py <work> x,y,dir[,label] ... : Lab profile (OpenCV Lab, median of a 3-px-wide line) of the no-metal
photo along the diffusion strip through (x,y); dir = v (strip vertical, profile along y) or h (along x).
Prints L/a/b every 2 px from -14..+14 and the min-L spot vs the mean of the two ends (|d| 9..14)."""
import sys, os
import numpy as np, cv2
work = sys.argv[1]
nm = np.load(os.path.join(work, "full", "nm.npy"), mmap_mode="r")
for arg in sys.argv[2:]:
    p = arg.split(","); x, y = float(p[0]), float(p[1]); d = p[2]; lab = p[3] if len(p) > 3 else ""
    xi, yi = int(round(x)), int(round(y))
    crop = np.ascontiguousarray(nm[yi - 20:yi + 21, xi - 20:xi + 21])
    L = cv2.cvtColor(crop, cv2.COLOR_BGR2LAB).astype(float)
    prof = []
    for o in range(-16, 17):
        if d == "v": w = L[20 + o, 19:22]
        else: w = L[19:22, 20 + o]
        prof.append(np.median(w, axis=0))
    prof = np.array(prof)
    ends = np.vstack([prof[16 + k] for k in list(range(-14, -8)) + list(range(9, 15))]).mean(0)
    mid = prof[16 - 5:16 + 6]; k = int(np.argmin(mid[:, 0])); c = mid[k]
    print(f"{lab:>12} ({x},{y}) {d}: centre(min L at {k-5:+d}) L{c[0]:.0f} a{c[1]:.0f} b{c[2]:.0f} | ends L{ends[0]:.0f} a{ends[1]:.0f} b{ends[2]:.0f}"
          f" | dL {c[0]-ends[0]:+.0f} da {c[1]-ends[1]:+.0f} db {c[2]-ends[2]:+.0f}")
    print("        L:", " ".join(f"{v:.0f}" for v in prof[::2, 0]))
    print("        a:", " ".join(f"{v:.0f}" for v in prof[::2, 1]))
    print("        b:", " ".join(f"{v:.0f}" for v in prof[::2, 2]))
