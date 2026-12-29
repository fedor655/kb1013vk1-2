"""silgal.py in.json prefix [half zoom cols per] : compact gallery, silicon photo only, turned so that the channel runs left-right for 'h' and up-down for 'v' (no turning), label = index and x,y"""
import sys, json, numpy as np, cv2
O = json.load(open(sys.argv[1])); pre = sys.argv[2]; h = int(sys.argv[3]) if len(sys.argv) > 3 else 17; z = float(sys.argv[4]) if len(sys.argv) > 4 else 3.2; cols = int(sys.argv[5]) if len(sys.argv) > 5 else 17; per = int(sys.argv[6]) if len(sys.argv) > 6 else 289
nm = np.load("full/nm.npy", mmap_mode="r"); S = int(2 * h * z); C = S + 3; Rr = S + 13
for p in range(0, len(O), per):
    q = O[p:p + per]; R = (len(q) + cols - 1) // cols; im = np.zeros((R * Rr, cols * C, 3), np.uint8)
    for i, o in enumerate(q):
        r, c = divmod(i, cols); x, y = int(round(o["x"])), int(round(o["y"])); a = np.ascontiguousarray(nm[max(0, y - h):y + h, max(0, x - h):x + h])
        if a.shape[:2] != (2 * h, 2 * h): continue
        b = cv2.resize(a, (S, S), interpolation=cv2.INTER_CUBIC); cv2.circle(b, (S // 2, S // 2), 6, (0, 0, 255), 1); im[r * Rr + 12:r * Rr + 12 + S, c * C:c * C + S] = b
        cv2.putText(im, f"{p + i} {x},{y}{o.get('o', '')}", (c * C, r * Rr + 10), cv2.FONT_HERSHEY_SIMPLEX, .33, (0, 255, 255) if o.get("type") == "p" else (120, 160, 255), 1, cv2.LINE_AA)
    cv2.imwrite(f"{pre}{p // per}.png", im); print(f"{pre}{p // per}.png", im.shape)
