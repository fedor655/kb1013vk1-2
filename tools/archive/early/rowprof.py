"""rowprof.py <work> y [y ...] [x0=2300] [x1=7400] [L=M] : runs of nets along a decoder row (y = row centre at x 3900,
tilt SLOPE); the value at each x is the majority of the 5 pixels y-2..y+2 (-1 = nothing)."""
import sys, os, collections
import numpy as np
SLOPE = 10 / 4210
w = sys.argv[1]
opt = dict(a.split("=", 1) for a in sys.argv[2:] if "=" in a)
ys = [int(a) for a in sys.argv[2:] if "=" not in a]
x0, x1 = int(opt.get("x0", 2300)), int(opt.get("x1", 7400))
g = np.load(os.path.join(w, f"gnet{opt.get('L', 'M')}.npy"), mmap_mode="r")
for y in ys:
    vals = []
    for x in range(x0, x1 + 1):
        sh = int(round((x - 3900) * SLOPE))
        c = collections.Counter(np.asarray(g[y - 2 + sh:y + 3 + sh, x]).tolist()).most_common(1)[0][0]
        vals.append(c)
    runs = []
    for x, v in zip(range(x0, x1 + 1), vals):
        if runs and runs[-1][2] == v: runs[-1][1] = x
        else: runs.append([x, x, v])
    print(f"y {y}: " + "  ".join(f"{a}-{b}:{v}" for a, b, v in runs if v != -1 or b - a >= 3))
