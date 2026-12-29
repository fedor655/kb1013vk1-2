"""mneckgal.py in.json out_prefix [half] [zoom] [cols] [per] : metal photo at each weak neck; the metal parts outlined (white = extracted metal), neck box in red"""
import sys, json, numpy as np, cv2
J = json.load(open(sys.argv[1])); pre = sys.argv[2]; h = int(sys.argv[3]) if len(sys.argv) > 3 else 28; z = float(sys.argv[4]) if len(sys.argv) > 4 else 3.8; cols = int(sys.argv[5]) if len(sys.argv) > 5 else 9; per = int(sys.argv[6]) if len(sys.argv) > 6 else 63
gm = np.load("gm.npy", mmap_mode="r"); gM = np.load("gcompM.npy", mmap_mode="r"); H, W = gM.shape
J = [o for o in J if any(o["only"])]; J.sort(key=lambda o: (o["box"][1] // 400, o["box"][0]))
S = int(2 * h * z); n = 0
for s in range(0, len(J), per):
    P = J[s:s + per]; R = (len(P) + cols - 1) // cols; im = np.zeros((R * (S + 14), cols * (S + 2), 3), np.uint8)
    for i, o in enumerate(P):
        x, y, w, hh = o["box"]; cx, cy = x + w // 2, y + hh // 2; x0, y0 = max(0, min(W - 2 * h, cx - h)), max(0, min(H - 2 * h, cy - h))
        c = cv2.resize(np.ascontiguousarray(gm[y0:y0 + 2 * h, x0:x0 + 2 * h]), (S, S), interpolation=cv2.INTER_CUBIC); g = np.asarray(gM[y0:y0 + 2 * h, x0:x0 + 2 * h])
        for v in np.unique(g):
            if v < 0: continue
            k = cv2.resize((g == v).astype(np.uint8), (S, S), interpolation=cv2.INTER_NEAREST); cs, _ = cv2.findContours(k, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
            cv2.drawContours(c, cs, -1, (255, 255, 255) if v == o["comp"] else (255, 160, 60), 1)
        cv2.rectangle(c, (int((x - x0) * z) - 2, int((y - y0) * z) - 2), (int((x + w - x0) * z) + 2, int((y + hh - y0) * z) + 2), (0, 0, 255), 1)
        r, q = divmod(i, cols); Y, X = r * (S + 14), q * (S + 2); im[Y + 13:Y + 13 + S, X:X + S] = c
        cv2.putText(im, f"{s + i}: {cx},{cy}", (X + 2, Y + 10), cv2.FONT_HERSHEY_SIMPLEX, 0.36, (0, 255, 255), 1, cv2.LINE_AA)
    cv2.imwrite(f"{pre}{n}.png", im); print(f"{pre}{n}.png", im.shape); n += 1
json.dump(J, open(pre + "_order.json", "w"))
