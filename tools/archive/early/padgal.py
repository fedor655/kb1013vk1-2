"""padgal.py <work> <first> <last> <out> [inward] [scale] : gallery of bond pads from padnets.json; each crop
extends `inward` px towards the die centre; metal components tinted (comp id hash colour), nets labelled."""
import sys, os, json
import numpy as np, cv2
work, a, b, outp = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
inward = int(sys.argv[5]) if len(sys.argv) > 5 else 450
sc = float(sys.argv[6]) if len(sys.argv) > 6 else 0.5
pads = json.load(open(os.path.join(work, "padnets.json")))
gm = np.load(os.path.join(work, "gm.npy"), mmap_mode="r")
cM = np.load(os.path.join(work, "gcompM.npy"), mmap_mode="r")
gM = np.load(os.path.join(work, "gnetM.npy"), mmap_mode="r")
cells = []
for j in range(a, b + 1):
    p = pads[j]; s = p["side"]; m = 40
    if s == "top": X0, Y0, X1, Y1 = p["x0"] - 120, p["y0"] - m, p["x1"] + 120, p["y1"] + inward
    elif s == "bottom": X0, Y0, X1, Y1 = p["x0"] - 120, p["y0"] - inward, p["x1"] + 120, p["y1"] + m
    elif s == "left": X0, Y0, X1, Y1 = p["x0"] - m, p["y0"] - 120, p["x1"] + inward, p["y1"] + 120
    else: X0, Y0, X1, Y1 = p["x0"] - inward, p["y0"] - 120, p["x1"] + m, p["y1"] + 120
    img = np.ascontiguousarray(gm[Y0:Y1, X0:X1]).copy()
    c = np.asarray(cM[Y0:Y1, X0:X1]); n = np.asarray(gM[Y0:Y1, X0:X1])
    ov = img.copy()
    for v in np.unique(c):
        if v < 0: continue
        h = (int(v) * 2654435761) & 0xffffff
        ov[c == v] = (60 + (h & 0x7f) * 3 // 2, 60 + (h >> 8 & 0x7f) * 3 // 2, 60 + (h >> 16 & 0x7f) * 3 // 2)
    img = cv2.addWeighted(img, 0.5, ov, 0.5, 0)
    # hatch the metal that is in no net
    nn = (c >= 0) & (n < 0)
    hatch = np.zeros_like(nn); hatch[::6, :] = True
    img[nn & hatch] = (0, 0, 255)
    cv2.rectangle(img, (p["x0"] - X0, p["y0"] - Y0), (p["x1"] - X0, p["y1"] - Y0), (0, 255, 255), 2)
    img = cv2.resize(img, (int(img.shape[1] * sc), int(img.shape[0] * sc)), interpolation=cv2.INTER_AREA)
    # label nets of touching comps
    yy = 14
    cv2.putText(img, f"{j} ({p['x']},{p['y']})", (3, yy), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)
    for r in p["nets"][:4]:
        yy += 13
        cv2.putText(img, f"c{r['comp']} n{r['net']} g{r['g']} p{r['sdp']} n{r['sdn']}", (3, yy), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (255, 255, 0), 1)
    cells.append(img)
# grid
cw = max(c.shape[1] for c in cells); ch = max(c.shape[0] for c in cells)
ncol = max(1, min(len(cells), 1800 // cw))
nrow = (len(cells) + ncol - 1) // ncol
G = np.zeros((nrow * (ch + 4), ncol * (cw + 4), 3), np.uint8)
for k, c in enumerate(cells):
    r_, q_ = divmod(k, ncol)
    G[r_ * (ch + 4):r_ * (ch + 4) + c.shape[0], q_ * (cw + 4):q_ * (cw + 4) + c.shape[1]] = c
cv2.imwrite(outp, G, [cv2.IMWRITE_JPEG_QUALITY, 88])
print(outp, G.shape)
