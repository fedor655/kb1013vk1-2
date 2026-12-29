"""vbridge.py <work> net:x0:x1:yA:yB [...] : columns where metal (gnetM) of `net` fills the gap between two rows.
yA < yB are the row centres at x = 3900; the rows tilt +SLOPE px per px.  For every x in [x0, x1] the gap
[yA + 7, yB - 7] (shifted by the tilt) is scanned; a column is a bridge if the net covers >= 80% of it.
Runs of bridge columns are printed with the net's diffusion (gnetD) under them."""
import sys, os
import numpy as np
SLOPE = 10 / 4210
w = sys.argv[1]
gM = np.load(os.path.join(w, "gnetM.npy"), mmap_mode="r"); gD = np.load(os.path.join(w, "gnetD.npy"), mmap_mode="r")
for spec in sys.argv[2:]:
    net, x0, x1, yA, yB = (int(float(v)) for v in spec.split(":"))
    cols = []
    for x in range(x0, x1 + 1):
        sh = int(round((x - 3900) * SLOPE))
        a, b = yA + 7 + sh, yB - 7 + sh
        col = np.asarray(gM[a:b + 1, x])
        if (col == net).mean() >= 0.8: cols.append(x)
    runs = []
    for x in cols:
        if runs and x == runs[-1][1] + 1: runs[-1][1] = x
        else: runs.append([x, x])
    print(f"net {net} rows {yA}/{yB} x {x0}..{x1}: {len(runs)} bridge runs")
    for r0, r1 in runs:
        xm = (r0 + r1) // 2; sh = int(round((xm - 3900) * SLOPE)); ym = (yA + yB) // 2 + sh
        dn = np.unique(np.asarray(gD[ym - 3:ym + 4, r0:r1 + 1]))
        print(f"   x {r0}..{r1} (w {r1 - r0 + 1}) at y~{ym}; diffusion nets there {dn.tolist()}")
