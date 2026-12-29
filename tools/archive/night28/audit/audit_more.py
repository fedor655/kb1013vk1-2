"""audit.py : random transistors of the finished netlist beside the photographs: left the die without metal, middle with metal, right the wires as we read them (yellow gate, green source, blue drain; hatched = metal)"""
import json, csv, random, numpy as np, cv2
P = "D:/"; W = "D:/kb1013-work/work/"
T = [t for t in csv.DictReader(open(P + "kb1013vk1-2/netlist/transistors.csv", encoding="utf8")) if t["found"] != "program"]; print(len(T), list(T[0])[:16])
nm = np.load(W + "full/nm.npy", mmap_mode="r"); m = np.load(W + "gm.npy", mmap_mode="r"); GM = np.load(W + "gnetM.npy", mmap_mode="r"); GD = np.load(W + "gnetD.npy", mmap_mode="r"); print(nm.shape, m.shape, GM.shape, GD.shape, GM.dtype)
random.seed(1013); A = random.sample(T, 36); seen = {q["id"] for q in A}; random.seed(777); L = [("more", q) for q in random.sample([q for q in T if q["id"] not in seen], 64)]
WW, HH, K = 330, 222, 2.9; tiles = []
def paint(t, x0, y0, w, h):
    base = np.array(nm[y0:y0 + h, x0:x0 + w]).astype(np.float32) * .55; gm, gd = np.array(GM[y0:y0 + h, x0:x0 + w]), np.array(GD[y0:y0 + h, x0:x0 + w])
    yy, xx = np.mgrid[0:h, 0:w]; hat = ((xx + yy) % 4) < 2
    for k, c in (("source", (90, 230, 90)), ("drain", (255, 170, 60)), ("gate", (40, 220, 255))):
        n = int(t[k]); base[gd == n] = np.array(c, np.float32) * .85; q = (gm == n) & hat; base[q] = c
    return base.clip(0, 255).astype(np.uint8)
for i, (g, t) in enumerate(L):
    x, y = float(t["x"]), float(t["y"]); w, h = round(WW / K), round(HH / K); x0, y0 = int(max(0, x - w / 2)), int(max(0, y - h / 2)); im = []
    for a in (np.array(nm[y0:y0 + h, x0:x0 + w]), np.array(m[y0:y0 + h, x0:x0 + w]), paint(t, x0, y0, w, h)):
        b = cv2.resize(a, (WW, HH), interpolation=cv2.INTER_CUBIC); cx, cy = int((x - x0) * K), int((y - y0) * K)
        for dx, dy in ((-16, 0), (16, 0), (0, -16), (0, 16)): cv2.line(b, (cx + dx, cy + dy), (cx + dx // 2, cy + dy // 2), (0, 0, 255), 2, cv2.LINE_AA)
        im.append(b)
    c = np.full((HH + 20, 3 * WW + 8, 3), 28, np.uint8)
    for j, b in enumerate(im): c[20:, j * (WW + 4):j * (WW + 4) + WW] = b
    cv2.putText(c, f"{i} {g} #{t['id'] if 'id' in t else ''} {t['type']} at {t['x']},{t['y']} w{t['width_px']} l{t['length_px']} g{t['gate']} s{t['source']} d{t['drain']} | {t['block']} | {t['found']} | {t['without_it']}", (4, 15), 0, .45, (255, 255, 255), 1, cv2.LINE_AA); tiles.append(c)
for p in range(0, len(tiles), 6): cv2.imwrite(f"m{p // 6:02d}.jpg", np.vstack(tiles[p:p + 6]), [cv2.IMWRITE_JPEG_QUALITY, 88])
json.dump([(g, t) for g, t in L], open("list_more.json", "w", encoding="utf8"), ensure_ascii=False); print(len(tiles))
