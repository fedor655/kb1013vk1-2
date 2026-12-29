"""ctgal.py in.json out_prefix [half zoom cols per] : silicon and metal photo side by side for a list of points {x, y, ...}; number + size + nets"""
import sys, json, numpy as np, cv2
J = json.load(open(sys.argv[1])); pre = sys.argv[2]; h = int(sys.argv[3]) if len(sys.argv) > 3 else 18; z = float(sys.argv[4]) if len(sys.argv) > 4 else 2.9; cols = int(sys.argv[5]) if len(sys.argv) > 5 else 9; per = int(sys.argv[6]) if len(sys.argv) > 6 else 108
nm = np.load("full/nm.npy", mmap_mode="r"); gm = np.load("gm.npy", mmap_mode="r"); H, W = gm.shape[:2]; S = int(2 * h * z); n = 0
for s in range(0, len(J), per):
    P = J[s:s + per]; R = (len(P) + cols - 1) // cols; im = np.zeros((R * (S + 13), cols * (2 * S + 4), 3), np.uint8)
    for i, o in enumerate(P):
        x0, y0 = int(max(0, min(W - 2 * h, round(o["x"]) - h))), int(max(0, min(H - 2 * h, round(o["y"]) - h))); r, q = divmod(i, cols); Y, X = r * (S + 13), q * (2 * S + 4)
        for k, a in enumerate((nm, gm)):
            c = cv2.resize(np.ascontiguousarray(a[y0:y0 + 2 * h, x0:x0 + 2 * h]), (S, S), interpolation=cv2.INTER_CUBIC)
            cv2.circle(c, (S // 2, S // 2), 1, (0, 0, 255), -1); im[Y + 12:Y + 12 + S, X + k * (S + 1):X + k * (S + 1) + S] = c
        cv2.putText(im, f"{s + i} {o['x']:.0f},{o['y']:.0f} {o.get('w', '')}x{o.get('h', '')} " + ",".join(str(v) for v in o.get("nets", [])), (X + 1, Y + 9), cv2.FONT_HERSHEY_SIMPLEX, 0.31, (0, 255, 255), 1, cv2.LINE_AA)
    cv2.imwrite(f"{pre}{n}.png", im); print(f"{pre}{n}.png", im.shape); n += 1
