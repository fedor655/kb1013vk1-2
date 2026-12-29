"""regal.py in.json prefix [cols per] : strips of smerge.json drawn on the silicon photo (outline yellow), members marked, scaled so that the whole strip fits"""
import sys, json, numpy as np, cv2
O = json.load(open(sys.argv[1])); pre = sys.argv[2]; cols = int(sys.argv[3]) if len(sys.argv) > 3 else 9; per = int(sys.argv[4]) if len(sys.argv) > 4 else 72; C = 200
nm = np.load("full/nm.npy", mmap_mode="r"); M = {t: np.load(f"lev_{t}.npy", mmap_mode="r") for t in (88, 96, 104, 112, 120, 128, 136)}; H, W = nm.shape[:2]
for p in range(0, len(O), per):
    q = O[p:p + per]; R = (len(q) + cols - 1) // cols; im = np.zeros((R * (C + 26), cols * (C + 4), 3), np.uint8)
    for i, o in enumerate(q):
        r, c = divmod(i, cols); a, b, w, h, n = o["box"]; pts = [m[1:3] for k in o["nets"] for m in k[3]]; xs = [v[0] for v in pts] + [a, a + w]; ys = [v[1] for v in pts] + [b, b + h]; x0, x1, y0, y1 = min(xs) - 14, max(xs) + 14, min(ys) - 14, max(ys) + 14; s = max(x1 - x0, y1 - y0, 56); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; x0, y0 = int(max(0, min(W - s - 1, cx - s / 2))), int(max(0, min(H - s - 1, cy - s / 2))); s = int(s); z = C / s
        g = cv2.resize(np.ascontiguousarray(nm[y0:y0 + s, x0:x0 + s]), (C, C), interpolation=cv2.INTER_CUBIC); k = cv2.resize((np.asarray(M[o["reg"][0]][y0:y0 + s, x0:x0 + s]) == o["reg"][1]).astype(np.uint8), (C, C), interpolation=cv2.INTER_NEAREST); cs, _ = cv2.findContours(k, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE); cv2.drawContours(g, cs, -1, (0, 255, 255), 1)
        for j, kk in enumerate(o["nets"]):
            for m in kk[3]: cv2.circle(g, (int((m[1] - x0 + .5) * z), int((m[2] - y0 + .5) * z)), 4 if m[0] == "dev" else 6, ((0, 0, 255), (255, 80, 0), (0, 255, 0), (255, 0, 255))[min(3, j)], 1)
        Y, X = r * (C + 26), c * (C + 4); im[Y + 25:Y + 25 + C, X:X + C] = g
        cv2.putText(im, f"{p + i} [{o['reg'][0]}] {a},{b} v{o['viol']} o{o['olive']}", (X, Y + 10), cv2.FONT_HERSHEY_SIMPLEX, .33, (0, 255, 255), 1, cv2.LINE_AA); cv2.putText(im, " ".join(f"{k[0]}({k[1]}{'*' if k[2] else ''})" for k in o["nets"][:4]), (X, Y + 21), cv2.FONT_HERSHEY_SIMPLEX, .33, (150, 255, 150), 1, cv2.LINE_AA)
    cv2.imwrite(f"{pre}{p // per}.png", im); print(f"{pre}{p // per}.png", im.shape)
