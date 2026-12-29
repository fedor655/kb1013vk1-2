# metaltest.py work tile dil thr_add  -- which metal pieces a wider step mask would join
import sys, os, json, numpy as np, cv2
from scipy import ndimage as ndi
from skimage import morphology
work, tid = sys.argv[1], sys.argv[2]; DIL, ADD = int(sys.argv[3]), int(sys.argv[4])
t = {t["id"]: t for t in json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]}[tid]
d = os.path.join(work, "tiles", tid); ox, oy = t["ox"], t["oy"]
mt = cv2.imread(os.path.join(d, "m.png")); nm = cv2.imread(os.path.join(d, "nm.png"))
L = cv2.cvtColor(cv2.GaussianBlur(nm, (3, 3), 0.8), cv2.COLOR_BGR2LAB)[..., 0]
Lm = cv2.cvtColor(cv2.GaussianBlur(mt, (3, 3), 0.8), cv2.COLOR_BGR2LAB)[..., 0]
gx = cv2.Sobel(L, cv2.CV_32F, 1, 0); gy = cv2.Sobel(L, cv2.CV_32F, 0, 1)
ve = cv2.GaussianBlur(gx * gx, (0, 0), 2.5) > cv2.GaussianBlur(gy * gy, (0, 0), 2.5)
cH = cv2.morphologyEx(Lm, cv2.MORPH_CLOSE, np.ones((1, 11), np.uint8))
cV = cv2.morphologyEx(Lm, cv2.MORPH_CLOSE, np.ones((11, 1), np.uint8))
BAR = int(os.environ.get("BAR", "0")); CAP = int(os.environ.get("CAP", "0"))
def seg(dil, add, bar=0):
    dk = (L < 100 + add).astype(np.uint8)
    base = Lm >= 155
    if os.environ.get("DIR"):
        # directional: widen the step only along the bridging direction
        s3 = cv2.dilate(dk, np.ones((3, 3), np.uint8)).astype(bool)
        sV = cv2.dilate(dk, np.ones((dil, 1), np.uint8)).astype(bool) | s3   # for vertical bridging (horizontal step)
        sH = cv2.dilate(dk, np.ones((1, dil), np.uint8)).astype(bool) | s3
        addH = sH & ve & ~base & (cH >= 155); addV = sV & ~ve & ~base & (cV >= 155)
    else:
        step = cv2.dilate(dk, np.ones((dil, dil), np.uint8)).astype(bool)
        addH = step & ve & ~base & (cH >= 155); addV = step & ~ve & ~base & (cV >= 155)
    if bar:
        H_, W_ = base.shape
        for add_, ax in ((addH, 0), (addV, 1)):
            lab, n = ndi.label(add_)
            for k, s_ in enumerate(ndi.find_objects(lab), 1):
                if s_ is None: continue
                ext = s_[ax].stop - s_[ax].start
                bad = ext > bar
                if not bad and CAP:
                    # capped bar: beyond both ends of the bar (along the step), next to the
                    # bar on either side, there must be no metal -> a line crossing the step
                    r0, r1, c0, c1 = s_[0].start, s_[0].stop, s_[1].start, s_[1].stop
                    if ax == 1:   # vertical bridging, bar runs along x
                        for cc in (c0 - CAP, c1 - 1 + CAP):
                            for rr in (r0 - 2, r1 + 1):
                                if 0 <= cc < W_ and 0 <= rr < H_ and base[rr, cc]: bad = True
                    else:
                        for rr in (r0 - CAP, r1 - 1 + CAP):
                            for cc in (c0 - 2, c1 + 1):
                                if 0 <= cc < W_ and 0 <= rr < H_ and base[rr, cc]: bad = True
                if bad: add_[s_][lab[s_] == k] = False
    m = base | addH | addV
    m = morphology.remove_small_holes(m, max_size=80); m = morphology.remove_small_objects(m, max_size=25)
    return m
m0 = seg(3, 5); m1 = seg(DIL, ADD, BAR)
l0, n0 = ndi.label(m0); l1, n1 = ndi.label(m1 | m0)
pairs = {}
both = (l0 > 0)
a = l1[both]; b = l0[both]
u = np.unique(np.stack([a, b], 1), axis=0)
from collections import defaultdict
grp = defaultdict(list)
for x, y in u: grp[x].append(y)
merges = {k: v for k, v in grp.items() if len(v) > 1}
print(tid, "old comps", n0, "new", n1, "merged groups", len(merges))
new_px = m1 & ~m0
mk = np.isin(l1, list(merges)) & new_px
lab, nb = ndi.label(mk)
out = []
for j, s_ in enumerate(ndi.find_objects(lab), 1):
    if s_ is None: continue
    yy, xx = np.nonzero(lab[s_] == j)
    out.append((int(xx.mean()) + s_[1].start + ox, int(yy.mean()) + s_[0].start + oy, len(yy)))
print(len(out), "bridge spots in merged groups")
json.dump(out, open(f"bridges_{tid}.json", "w"))
# debug picture: metal photo, old metal outline green, joining pixels red
img = mt.copy()
cnt, _ = cv2.findContours(m0.astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
cv2.drawContours(img, cnt, -1, (0, 200, 0), 1)
img[mk] = (0, 0, 255)
for x, y, n in out: cv2.circle(img, (x - ox, y - oy), 9, (255, 0, 255), 1)
if len(sys.argv) > 5:
    x0, y0, x1, y1 = map(int, sys.argv[5:9])
    img = img[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
    img = cv2.resize(img, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST)
cv2.imwrite(f"bridges_{tid}.png", img)
