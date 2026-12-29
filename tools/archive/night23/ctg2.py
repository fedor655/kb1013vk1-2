"""ctg2.py : gallery of unlinked contact squares (silicon left, metal right), label = index x,y metal(count) side:net(count)"""
import json, numpy as np, cv2, collections, sys
U = json.load(open("../out/ulct.json")); T = json.load(open("chip_netlist.json"))["transistors"]; cnt = collections.Counter(t[k] for t in T for k in "gsd"); sel = []
for o in U:
    x, y = o["x"], o["y"]
    if min(o["w"], o["h"]) < 9.5 or max(o["w"], o["h"]) > 32 or o["B"] > 130: continue
    if 3284 < y < 3360 and o["metal"] is None: continue
    if 6255 < x < 6330 and 4190 < y < 4660: continue
    if 7080 < x < 7095 and 5090 < y < 6470: continue
    s = {k: v for k, v in o["sides"].items() if v["area"] >= 24 and (v["net"] is None or v["net"] != o["metal"])}
    if not s: continue
    o["cand"] = s; sel.append(o)
sel.sort(key=lambda o: (o["y"] // 300, o["x"])); json.dump(sel, open("../out/ctsel.json", "w")); print(len(sel))
nm = np.load("full/nm.npy", mmap_mode="r"); gm = np.load("gm.npy", mmap_mode="r"); h, z, cols = 22, 2.9, 7; S = int(2 * h * z); per = 84
for p in range(0, len(sel), per):
    q = sel[p:p + per]; R = (len(q) + cols - 1) // cols; im = np.zeros((R * (S + 25), cols * (2 * S + 6), 3), np.uint8)
    for i, o in enumerate(q):
        r, c = divmod(i, cols); x0, y0 = int(o["x"]) - h, int(o["y"]) - h
        for k, a in enumerate((nm, gm)):
            b = np.ascontiguousarray(a[max(0, y0):y0 + 2 * h, max(0, x0):x0 + 2 * h])
            if b.shape[:2] != (2 * h, 2 * h): continue
            im[r * (S + 25) + 24:r * (S + 25) + 24 + S, c * (2 * S + 6) + k * (S + 1):c * (2 * S + 6) + k * (S + 1) + S] = cv2.resize(b, (S, S), interpolation=cv2.INTER_CUBIC)
        cv2.putText(im, f"{p + i} {o['x']:.0f},{o['y']:.0f} M {o['metal']}({cnt.get(o['metal'], 0)})", (c * (2 * S + 6), r * (S + 25) + 10), cv2.FONT_HERSHEY_SIMPLEX, .34, (0, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(im, " ".join(f"{k}:{v['net']}({cnt.get(v['net'], 0)})/{v['area']}" for k, v in o["cand"].items())[:44], (c * (2 * S + 6), r * (S + 25) + 21), cv2.FONT_HERSHEY_SIMPLEX, .31, (150, 255, 150), 1, cv2.LINE_AA)
    cv2.imwrite(f"../out/cts{p // per}.png", im); print(f"cts{p // per}.png", im.shape)
