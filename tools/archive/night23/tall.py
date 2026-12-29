"""tall.py out.png x0 x1 zoom y0 y1 [y0 y1 ...] : clean silicon + metal photo of tall columns side by side, device dots of the netlist"""
import sys, json, numpy as np, cv2
nm = np.load("full/nm.npy", mmap_mode="r"); gm = np.load("gm.npy", mmap_mode="r"); T = json.load(open("chip_netlist.json"))["transistors"]
out = sys.argv[1]; x0, x1 = int(sys.argv[2]), int(sys.argv[3]); z = float(sys.argv[4]); Y = [int(v) for v in sys.argv[5:]]; cols = []; H = max(Y[i + 1] - Y[i] for i in range(0, len(Y), 2))
for i in range(0, len(Y), 2):
    y0, y1 = Y[i], Y[i + 1]
    for a in (nm, gm):
        c = np.zeros((H, x1 - x0, 3), np.uint8); c[:y1 - y0] = a[y0:y1, x0:x1]; c = cv2.resize(c, None, fx=z, fy=z, interpolation=cv2.INTER_CUBIC)
        if a is nm:
            for y in range((y0 // 20 + 1) * 20, y1, 20):
                cv2.line(c, (0, int((y - y0) * z)), (6, int((y - y0) * z)), (0, 255, 255), 1)
                if y % 100 == 0: cv2.putText(c, str(y), (8, int((y - y0) * z) + 4), cv2.FONT_HERSHEY_SIMPLEX, .38, (0, 255, 255), 1, cv2.LINE_AA)
        else:
            for t in T:
                if x0 <= t["x"] < x1 and y0 <= t["y"] < y1: cv2.circle(c, (int((t["x"] - x0 + .5) * z), int((t["y"] - y0 + .5) * z)), 2, (0, 0, 255) if t["type"] == "n" else (255, 60, 0), -1)
        cols.append(c); cols.append(np.full((c.shape[0], 2, 3), 255, np.uint8))
im = np.hstack(cols); cv2.imwrite(out, im); print(im.shape)
