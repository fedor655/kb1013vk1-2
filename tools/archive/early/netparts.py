"""netparts.py <work> net [box=x0,y0,x1,y1]: connected pieces of a net on the global metal and diffusion maps
(bbox, size), to see what the net is made of and where its pieces meet."""
import sys, os
import numpy as np
from scipy import ndimage as ndi
a = sys.argv[1:]; opt = dict(x.split("=", 1) for x in a[2:] if "=" in x)
work = a[0]; n = int(a[1])
bx = [int(v) for v in opt.get("box", "0,0,10258,7760").split(",")]
for lay in ("M", "D"):
    G = np.load(os.path.join(work, f"gnet{lay}.npy"), mmap_mode="r")
    sub = np.asarray(G[bx[1]:bx[3], bx[0]:bx[2]]) == n
    lab, k = ndi.label(sub, np.ones((3, 3)))
    if not k: print(lay, "none"); continue
    sl = ndi.find_objects(lab); sz = ndi.sum(sub, lab, range(1, k + 1))
    print(f"{lay}: {k} pieces")
    for i in np.argsort(-sz)[:40]:
        s = sl[i]
        print(f"   {lay}{i}: {int(sz[i])} px  x {s[1].start + bx[0]}-{s[1].stop + bx[0]}  y {s[0].start + bx[1]}-{s[0].stop + bx[1]}")
