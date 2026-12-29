"""padfind.py <work> : bond pads on the global warped metal mosaic (gm.npy): pink (LAB a >= 134) or gold
(LAB b >= 140) squares 120..300 px within 700 px of the die edge. Writes pads2.json and pads2_ov.jpg."""
import sys, os, json, math
import numpy as np, cv2
from scipy import ndimage as ndi
work = sys.argv[1]
gm = np.load(os.path.join(work, "gm.npy"))
DIE = (850, 400, 9600, 7400); E = 700
H, W = gm.shape[:2]
band = np.zeros((H, W), bool); band[DIE[1]:DIE[3], DIE[0]:DIE[2]] = True
band[DIE[1] + E:DIE[3] - E, DIE[0] + E:DIE[2] - E] = False
lab = cv2.cvtColor(gm, cv2.COLOR_BGR2LAB)
pink = (lab[..., 1] >= 134) & (lab[..., 0] >= 95)
gold = lab[..., 2] >= 140
del lab
m = ((pink | gold) & band).astype(np.uint8)
m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((15, 15), np.uint8))
l, n = ndi.label(m)
pads = []
for i, sl in enumerate(ndi.find_objects(l), start=1):
    if sl is None: continue
    h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
    if not (110 <= h <= 300 and 110 <= w <= 300) or max(h, w) > 1.7 * min(h, w): continue
    mk = l[sl] == i
    fill = mk.sum() / (h * w)
    if fill < 0.5: continue
    gfrac = (gold[sl] & mk).sum() / mk.sum()
    cx, cy = (sl[1].start + sl[1].stop) / 2, (sl[0].start + sl[0].stop) / 2
    pads.append(dict(x=round(cx), y=round(cy), x0=sl[1].start, y0=sl[0].start, x1=sl[1].stop, y1=sl[0].stop,
                     fill=round(float(fill), 2), ball=round(float(gfrac), 2)))
cxd, cyd = (DIE[0] + DIE[2]) / 2, (DIE[1] + DIE[3]) / 2
pads.sort(key=lambda p: math.atan2(p["y"] - cyd, p["x"] - cxd))
json.dump(pads, open(os.path.join(work, "pads2.json"), "w"), indent=0)
k = 8
ov = cv2.resize(gm[::2, ::2], (W // k, H // k), interpolation=cv2.INTER_AREA)
for j, p in enumerate(pads):
    cv2.rectangle(ov, (p["x0"] // k, p["y0"] // k), (p["x1"] // k, p["y1"] // k), (0, 255, 0) if p["ball"] > 0.05 else (0, 0, 255), 2)
    cv2.putText(ov, str(j), (p["x"] // k - 8, p["y"] // k + 5), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 0), 1)
cv2.imwrite(os.path.join(work, "pads2_ov.jpg"), ov, [cv2.IMWRITE_JPEG_QUALITY, 85])
print(len(pads), "pads")
for j, p in enumerate(pads):
    print(j, p)
