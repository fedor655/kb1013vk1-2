"""pv.py x0 y0 x1 y1 zoom out.png [net,net..] : both photos side by side (left silicon, right metal) with a coordinate grid; the nets are outlined
(metal magenta, diffusion yellow / cyan for the 2nd net ...), the transistors of the current netlist are marked with their ids and types."""
import sys, os, json, numpy as np, cv2
W = os.environ.get("WORK", r"D:/kb1013-work/work")
x0, y0, x1, y1, K = map(int, sys.argv[1:6]); out = sys.argv[6]; nets = [int(v) for v in sys.argv[7].split(",")] if len(sys.argv) > 7 and sys.argv[7] else []
nm = np.load(W + "/full/nm.npy", mmap_mode="r"); gm = np.load(W + "/gm.npy", mmap_mode="r"); gM = np.load(W + "/gnetM.npy", mmap_mode="r"); gD = np.load(W + "/gnetD.npy", mmap_mode="r")
nl = json.load(open(W + "/chip_netlist.json")); T = [t for t in nl["transistors"] if x0 <= t["x"] < x1 and y0 <= t["y"] < y1]
C = [(255, 0, 255), (0, 255, 255), (255, 255, 0), (0, 160, 255), (0, 255, 0), (255, 255, 255)]
def pane(img):
    a = cv2.resize(np.asarray(img[y0:y1, x0:x1]).copy(), None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC)
    for i, n in enumerate(nets):
        for g, th in ((gM, 2), (gD, 1)):
            m = cv2.resize((np.asarray(g[y0:y1, x0:x1]) == n).astype(np.uint8), None, fx=K, fy=K, interpolation=cv2.INTER_NEAREST)
            c, _ = cv2.findContours(m, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE); cv2.drawContours(a, c, -1, C[i % 6], th)
    st = 10 if (x1 - x0) <= 160 else 20 if (x1 - x0) <= 320 else 50
    for x in range((x0 // st + 1) * st, x1, st): cv2.line(a, ((x - x0) * K, 0), ((x - x0) * K, 6), (255, 255, 255), 1); cv2.putText(a, str(x), ((x - x0) * K - 14, 17), 0, 0.36, (0, 0, 0), 3); cv2.putText(a, str(x), ((x - x0) * K - 14, 17), 0, 0.36, (255, 255, 255), 1)
    for y in range((y0 // st + 1) * st, y1, st): cv2.line(a, (0, (y - y0) * K), (6, (y - y0) * K), (255, 255, 255), 1); cv2.putText(a, str(y), (8, (y - y0) * K + 4), 0, 0.36, (0, 0, 0), 3); cv2.putText(a, str(y), (8, (y - y0) * K + 4), 0, 0.36, (255, 255, 255), 1)
    for t in T:
        p = (int((t["x"] - x0) * K), int((t["y"] - y0) * K)); c = (60, 60, 255) if t["type"] == "n" else (255, 120, 0); cv2.circle(a, p, 4, (0, 0, 0), -1); cv2.circle(a, p, 3, c, -1)
        if K >= 4: cv2.putText(a, str(t["id"]), (p[0] + 5, p[1] - 3), 0, 0.34, (0, 0, 0), 3); cv2.putText(a, str(t["id"]), (p[0] + 5, p[1] - 3), 0, 0.34, (255, 255, 255), 1)
    return a
A = np.hstack([pane(nm), np.full(((y1 - y0) * K, 6, 3), 128, np.uint8), pane(gm)]); cv2.imwrite(out, A); print(A.shape)
for t in sorted(T, key=lambda t: (t["y"], t["x"])): print(t["type"], t["id"], (t["x"], t["y"]), "g", t["g"], "s", t["s"], "d", t["d"], str(t.get("tile"))[-12:])
