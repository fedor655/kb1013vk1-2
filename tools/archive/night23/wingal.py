"""wingal.py in.json prefix [half=17 zoom=3.9 cols=7 per=56] : silicon | metal for window candidates (thin cross ticks at the border mark the centre row / column)"""
import sys, json, numpy as np, cv2
O = json.load(open(sys.argv[1])); pre = sys.argv[2]; h = int(sys.argv[3]) if len(sys.argv) > 3 else 17; z = float(sys.argv[4]) if len(sys.argv) > 4 else 3.9; cols = int(sys.argv[5]) if len(sys.argv) > 5 else 7; per = int(sys.argv[6]) if len(sys.argv) > 6 else 56
nm = np.load("full/nm.npy", mmap_mode="r"); gm = np.load("gm.npy", mmap_mode="r"); S = int(2 * h * z)
for s in range(0, len(O), per):
    q = O[s:s + per]; R = (len(q) + cols - 1) // cols; im = np.zeros((R * (S + 14), cols * (2 * S + 5), 3), np.uint8)
    for i, o in enumerate(q):
        r, c = divmod(i, cols); Y, X = r * (S + 14), c * (2 * S + 5); x0, y0 = int(round(o["x"])) - h, int(round(o["y"])) - h
        for k, a in enumerate((nm, gm)):
            g = cv2.resize(np.ascontiguousarray(a[y0:y0 + 2 * h, x0:x0 + 2 * h]), (S, S), interpolation=cv2.INTER_CUBIC); m = int((h + .5) * z)
            if k == 0:
                for p1, p2 in (((m, 0), (m, 7)), ((m, S - 7), (m, S)), ((0, m), (7, m)), ((S - 7, m), (S, m))): cv2.line(g, p1, p2, (0, 0, 255), 1)
            im[Y + 13:Y + 13 + S, X + k * (S + 1):X + k * (S + 1) + S] = g
        cv2.putText(im, f"{o.get('i', s + i)} {o['x']:.0f},{o['y']:.0f} {o['w']}x{o['h']} e{o.get('ear', '')} {o.get('gn', '')}", (X + 1, Y + 10), cv2.FONT_HERSHEY_SIMPLEX, .34, (0, 255, 255), 1, cv2.LINE_AA)
    cv2.imwrite(f"{pre}{s // per}.png", im); print(f"{pre}{s // per}.png", im.shape)
