"""piecegal.py in.json prefix [half zoom cols per] : silicon photo with the outline of the listed piece (yellow), its contacts (red cross), nets"""
import sys, json, numpy as np, cv2
J = json.load(open(sys.argv[1])); pre = sys.argv[2]; h = int(sys.argv[3]) if len(sys.argv) > 3 else 24; z = float(sys.argv[4]) if len(sys.argv) > 4 else 3; cols = int(sys.argv[5]) if len(sys.argv) > 5 else 12; per = int(sys.argv[6]) if len(sys.argv) > 6 else 144
nm = np.load("full/nm.npy", mmap_mode="r"); gp = np.load("gpieceD.npy", mmap_mode="r"); H, W = min(nm.shape[0], gp.shape[0]), min(nm.shape[1], gp.shape[1]); S = int(2 * h * z); n = 0
tiles = {t["id"]: j for j, t in enumerate(json.load(open("tiles/tiles.json"))["tiles"])}
for s in range(0, len(J), per):
    P = J[s:s + per]; R = (len(P) + cols - 1) // cols; im = np.zeros((R * (S + 12), cols * (S + 3), 3), np.uint8)
    for i, o in enumerate(P):
        cx, cy = o["x"], o["y"]
        if o.get("links") and o["box"][2] - o["box"][0] > 2 * h - 8 or o.get("links") and o["box"][3] - o["box"][1] > 2 * h - 8: cx, cy = o["links"][0][1], o["links"][0][2]
        x0, y0 = int(max(0, min(W - 2 * h, round(cx) - h))), int(max(0, min(H - 2 * h, round(cy) - h))); r, q = divmod(i, cols); Y, X = r * (S + 12), q * (S + 3)
        c = cv2.resize(np.ascontiguousarray(nm[y0:y0 + 2 * h, x0:x0 + 2 * h]), (S, S), interpolation=cv2.INTER_CUBIC); g = np.asarray(gp[y0:y0 + 2 * h, x0:x0 + 2 * h]) == tiles[o["key"][0]] * 100000 + o["key"][2]
        ix = (np.arange(S) / z).astype(int); G = g[np.ix_(ix, ix)]; e = np.zeros(G.shape, bool); e[:, 1:] |= G[:, 1:] != G[:, :-1]; e[1:] |= G[1:] != G[:-1]; c[e] = (0, 255, 255)
        for l in o.get("links", []):
            px, py = int((l[1] - x0) * z), int((l[2] - y0) * z); cv2.drawMarker(c, (px, py), {"contact": (0, 0, 255), "strip": (0, 255, 0), "ghost": (255, 0, 255)}.get(l[0], (255, 160, 0)), cv2.MARKER_CROSS, 7, 1)
        for t in o.get("term", []): cv2.circle(c, (int((t[1] - x0) * z), int((t[2] - y0) * z)), 4, (255, 255, 255), 1)
        im[Y + 11:Y + 11 + S, X:X + S] = c; cv2.putText(im, f"{s + i} {o['x']:.0f},{o['y']:.0f} {o['net']} {o.get('closed', '')}", (X + 1, Y + 8), cv2.FONT_HERSHEY_SIMPLEX, 0.29, (0, 255, 255), 1, cv2.LINE_AA)
    cv2.imwrite(f"{pre}{n}.png", im); print(f"{pre}{n}.png", im.shape); n += 1
