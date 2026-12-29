"""devgal.py in.json prefix [half zoom cols per] : silicon / metal photo; the bar = source-drain axis of the netlist (red n, blue p); second text line = nets the strips show (up,down,left,right)"""
import sys, json, numpy as np, cv2
J = json.load(open(sys.argv[1])); pre = sys.argv[2]; h = int(sys.argv[3]) if len(sys.argv) > 3 else 20; z = float(sys.argv[4]) if len(sys.argv) > 4 else 2.7; cols = int(sys.argv[5]) if len(sys.argv) > 5 else 9; per = int(sys.argv[6]) if len(sys.argv) > 6 else 99
nm = np.load("full/nm.npy", mmap_mode="r"); gm = np.load("gm.npy", mmap_mode="r"); H, W = gm.shape[:2]; S = int(2 * h * z); n = 0
for s in range(0, len(J), per):
    P = J[s:s + per]; R = (len(P) + cols - 1) // cols; im = np.zeros((R * (S + 23), cols * (2 * S + 4), 3), np.uint8)
    for i, o in enumerate(P):
        x0, y0 = int(max(0, min(W - 2 * h, round(o["x"]) - h))), int(max(0, min(H - 2 * h, round(o["y"]) - h))); r, q = divmod(i, cols); Y, X = r * (S + 23), q * (2 * S + 4)
        for k, a in enumerate((nm, gm)):
            c = cv2.resize(np.ascontiguousarray(a[y0:y0 + 2 * h, x0:x0 + 2 * h]), (S, S), interpolation=cv2.INTER_CUBIC); px, py = int((o["x"] - x0 + .5) * z), int((o["y"] - y0 + .5) * z)
            if k == 0:
                L = int(9 * z); col = (0, 0, 255) if o["type"] == "n" else (255, 60, 0)
                if o.get("o", "v") == "v": cv2.line(c, (px, py - L), (px, py + L), col, 1)
                else: cv2.line(c, (px - L, py), (px + L, py), col, 1)
            else: cv2.circle(c, (px, py), 1, (0, 0, 255), -1)
            im[Y + 22:Y + 22 + S, X + k * (S + 1):X + k * (S + 1) + S] = c
        cv2.putText(im, f"{s + i} {o['x']:.0f},{o['y']:.0f} {o['type']} {o['g']}:{o['s']}/{o['d']}", (X + 1, Y + 9), cv2.FONT_HERSHEY_SIMPLEX, 0.33, (0, 255, 255), 1, cv2.LINE_AA)
        if "r" in o: cv2.putText(im, ",".join(o["r"]) + f" {o['w']}x{o['h']} L{o['L']} A{o['A']} B{o['B']} {o['tile']}"[:46], (X + 1, Y + 19), cv2.FONT_HERSHEY_SIMPLEX, 0.3, (150, 255, 150), 1, cv2.LINE_AA)
        elif "exp" in o:
            f = lambda j, d: ("-" if not o["sides"][d] else o["sides"][d]["c"].replace("S", "") + (str(o["exp"][j]) if o["exp"][j] is not None else "?"))
            cv2.putText(im, f"u{f(0, 'u')} d{f(1, 'd')} l{f(2, 'l')} r{f(3, 'r')}", (X + 1, Y + 19), cv2.FONT_HERSHEY_SIMPLEX, 0.31, (150, 255, 150), 1, cv2.LINE_AA)
    cv2.imwrite(f"{pre}{n}.png", im); print(f"{pre}{n}.png", im.shape); n += 1
