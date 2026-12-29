# joinbars.py: after metaltest's seg(): list the added components that touch 2+ old metal pieces
import sys, os, runpy
sys.argv = [sys.argv[0]] + sys.argv[1:]
g = runpy.run_path(os.path.join(os.path.dirname(__file__), "metaltest.py"), run_name="mt")
np, ndi, cv2 = g["np"], g["ndi"], g["cv2"]
m0, m1, l0, ox, oy = g["m0"], g["m1"], g["l0"], g["ox"], g["oy"]
add = m1 & ~m0
lab, nb = ndi.label(add, structure=np.ones((3, 3)))
res = []
for j, s_ in enumerate(ndi.find_objects(lab), 1):
    if s_ is None: continue
    y0, y1, x0, x1 = max(0, s_[0].start - 1), s_[0].stop + 1, max(0, s_[1].start - 1), s_[1].stop + 1
    comp = lab[y0:y1, x0:x1] == j
    ring = cv2.dilate(comp.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    olds = set(l0[y0:y1, x0:x1][ring].ravel()) - {0}
    if len(olds) >= 2:
        res.append((x0 + ox, y0 + oy, x1 - x0, y1 - y0, len(olds)))
print(len(res), "joining bars")
for r in res[:40]: print(r)
# optional crop view: JB_BOX=x0,y0,x1,y1 -> joinbars_view.png (metal photo, old outlines green, joining bars red, nm photo)
box = os.environ.get("JB_BOX")
if box:
    x0, y0, x1, y1 = map(int, box.split(","))
    mt, nm = g["mt"], g["nm"]
    img = mt.copy()
    cnt, _ = cv2.findContours(m0.astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(img, cnt, -1, (0, 200, 0), 1)
    for (bx, by, bw, bh, n) in res:
        sl = (slice(by - oy, by - oy + bh), slice(bx - ox, bx - ox + bw))
        img[sl][add[sl]] = (0, 0, 255)
    a = img[y0 - oy:y1 - oy, x0 - ox:x1 - ox]; b = nm[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
    up = lambda q: cv2.resize(q, None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST)
    cv2.imwrite("joinbars_view.png", np.vstack([up(a), np.full((4, up(a).shape[1], 3), 255, np.uint8), up(b)]))
