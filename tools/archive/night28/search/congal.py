"""congal.py work list out netlist : gallery of the suspicious contacts, both photographs side by side; blue = p transistor, magenta = n transistor, yellow = capacitor"""
import json, sys, numpy as np, cv2
W, LST, OUT, F = sys.argv[1:5]; q = json.load(open(LST)); nl = json.load(open(F, encoding="utf8")); T, C = nl["transistors"], nl["caps"]; nm = np.load(W + "/full/nm.npy", mmap_mode="r"); m = np.load(W + "/gm.npy", mmap_mode="r")
q.sort(key=lambda w: (round(w["y"] / 40), w["x"])); json.dump(q, open(LST, "w")); WW, HH = 172, 124; tiles = []; tx = np.array([(t["x"], t["y"], t["type"] == "p") for t in T]); cx = np.array([(t["x"], t["y"]) for t in C])
for i, w in enumerate(q):
    b = w["b"]; k = max(.36, (b[2] - b[0] + 22) / WW, (b[3] - b[1] + 18) / HH); hw, hh = int(WW * k / 2), int(HH * k / 2); x0, y0 = int(w["x"] - hw), int(w["y"] - hh); out = []; f = WW / (2 * hw)
    for a in (nm, m):
        g = np.array(a[max(0, y0):y0 + 2 * hh, max(0, x0):x0 + 2 * hw]); im = cv2.resize(g, (WW, HH), interpolation=cv2.INTER_AREA if k > 1 else cv2.INTER_CUBIC); cv2.rectangle(im, (int((b[0] - x0) * f) - 2, int((b[1] - y0) * f) - 2), (int((b[2] + 1 - x0) * f) + 2, int((b[3] + 1 - y0) * f) + 2), (0, 0, 255), 1)
        for L, col in ((tx, None), (cx, (0, 220, 255))):
            s = L[(abs(L[:, 0] - w["x"]) < hw) & (abs(L[:, 1] - w["y"]) < hh)]
            for t in s: cv2.circle(im, (int((t[0] - x0) * f), int((t[1] - y0) * f)), 3, col or ((255, 60, 0) if t[2] else (220, 0, 220)), -1)
        out.append(im)
    c = np.full((HH + 13, 2 * WW + 4, 3), 30, np.uint8); c[13:, :WW] = out[0]; c[13:, WW + 2:2 * WW + 2] = out[1]; cv2.putText(c, f"{i} {w['x']:.0f},{w['y']:.0f} {b[2]-b[0]+1}x{b[3]-b[1]+1} m{','.join(map(str, w['m'][:2]))} d{','.join(map(str, w['d'][:2]))}", (2, 10), 0, .36, (255, 255, 255), 1, cv2.LINE_AA); tiles.append(c)
per, cols = 44, 4
for p in range(0, len(tiles), per):
    t = tiles[p:p + per]; t += [np.zeros_like(tiles[0])] * (-len(t) % cols); cv2.imwrite(f"{OUT}_{p // per}.jpg", np.vstack([np.hstack(t[j:j + cols]) for j in range(0, len(t), cols)]), [cv2.IMWRITE_JPEG_QUALITY, 84])
print(len(tiles), "страниц", (len(tiles) + per - 1) // per)
