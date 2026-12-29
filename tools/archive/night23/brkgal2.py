"""brkgal.py in.json prefix [half zoom cols per] : metal photo at places where two metal pieces nearly touch; the two pieces outlined white / cyan, others dim blue; label = index x,y nets(count)"""
import sys, json, numpy as np, cv2
O = json.load(open(sys.argv[1])); pre = sys.argv[2]; h = int(sys.argv[3]) if len(sys.argv) > 3 else 24; z = float(sys.argv[4]) if len(sys.argv) > 4 else 3.9; cols = int(sys.argv[5]) if len(sys.argv) > 5 else 10; per = int(sys.argv[6]) if len(sys.argv) > 6 else 80
gm = np.load("gm.npy", mmap_mode="r"); nm = np.load("full/nm.npy", mmap_mode="r"); gM = np.load("gcompM.npy", mmap_mode="r"); gp = np.load("gpieceM.npy", mmap_mode="r"); H, W = min(gM.shape[0], gp.shape[0]), min(gM.shape[1], gp.shape[1]); S = int(2 * h * z)
for p in range(0, len(O), per):
    q = O[p:p + per]; R = (len(q) + cols - 1) // cols; im = np.zeros((R * (2 * S + 18), cols * (S + 3), 3), np.uint8)
    for i, o in enumerate(q):
        r, c = divmod(i, cols); x0, y0 = max(0, min(W - 2 * h, int(o["x"]) - h)), max(0, min(H - 2 * h, int(o["y"]) - h)); a = cv2.resize(np.ascontiguousarray(gm[y0:y0 + 2 * h, x0:x0 + 2 * h]), (S, S), interpolation=cv2.INTER_CUBIC)
        g = np.asarray(gM[y0:y0 + 2 * h, x0:x0 + 2 * h]); pp = np.asarray(gp[y0:y0 + 2 * h, x0:x0 + 2 * h])
        def ol(m, col, t=1):
            k = cv2.resize(m.astype(np.uint8), (S, S), interpolation=cv2.INTER_NEAREST); cs, _ = cv2.findContours(k, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE); cv2.drawContours(a, cs, -1, col, t)
        ol((g > 0) & (g != o["ca"]) & (g != o["cb"]), (200, 90, 0))
        orph = (g <= 0) & (pp > 0)
        for k, col in ((o["ca"], (255, 255, 255)), (o["cb"], (255, 255, 0))): ol(g == k if k > 0 else orph, col)
        X, Y = int((o["x"] - x0 + .5) * z), int((o["y"] - y0 + .5) * z); cv2.circle(a, (X, Y), 7, (0, 0, 255), 1)
        im[r * (2 * S + 18) + 14:r * (2 * S + 18) + 14 + S, c * (S + 3):c * (S + 3) + S] = a; im[r * (2 * S + 18) + 16 + S:r * (2 * S + 18) + 16 + 2 * S, c * (S + 3):c * (S + 3) + S] = cv2.resize(np.ascontiguousarray(nm[y0:y0 + 2 * h, x0:x0 + 2 * h]), (S, S), interpolation=cv2.INTER_CUBIC)
        cv2.putText(im, f"{o.get('idx', p + i)} {o['x']},{o['y']} {o['a'] if o['a'] is not None else '-'}({o['na']}) {o['b'] if o['b'] is not None else '-'}({o['nb']})", (c * (S + 3), r * (2 * S + 18) + 10), cv2.FONT_HERSHEY_SIMPLEX, .31, (0, 255, 255), 1, cv2.LINE_AA)
    cv2.imwrite(f"{pre}{p // per}.png", im); print(f"{pre}{p // per}.png", im.shape)
