import json, sys, numpy as np, cv2
nm = np.load("full/nm.npy", mmap_mode="r"); g = [o for o in json.load(open("../out/gatechk.json")) if "bad" not in o]; H, W = nm.shape[:2]; R = 34
def ear(P, e):                                  # P: profile from the centre outwards, e: core edge
    n = len(P); i = e
    while i < n and P[i] >= 75: i += 1          # reach the frame
    while i < n and P[i] < 85: i += 1           # leave it
    best = 0.0; pos = None
    for j in range(i + 1, min(n - 2, i + 7)):
        if P[j] <= P[j - 1] and P[j] <= P[j + 1]:
            a = max(P[i - 1:j]) - P[j]; b = max(P[j + 1:j + 5]) - P[j]; v = min(a, b)
            if P[j] > 55 and v > best: best, pos = float(v), j - e
    return best, pos
for o in g:
    x, y = int(round(o["x"])), int(round(o["y"]))
    if not (R < x < W - R and R < y < H - R): o["ear"] = None; continue
    L = cv2.cvtColor(np.ascontiguousarray(nm[y - R:y + R + 1, x - R:x + R + 1]), cv2.COLOR_BGR2LAB)[..., 0].astype(float); s = []
    ho = o["orient"] == "h"; a, b = (o["core"][0], o["core"][2]) if ho else (o["core"][1], o["core"][3]); lo, hi = (o["core"][1], o["core"][3]) if ho else (o["core"][0], o["core"][2])
    for m in sorted({(a + b) // 2, a + (b - a) // 4, b - (b - a) // 4}):
        P = L[:, R + m - 1:R + m + 2].mean(1) if ho else L[R + m - 1:R + m + 2].mean(0)
        s += [ear(P[R::-1], max(0, -lo)) + ("-",), ear(P[R:], max(0, hi)) + ("+",)]
    o["ear"] = [max((q[0] for q in s if q[2] == k), default=0) for k in "-+"]
json.dump(g, open("../out/ears.json", "w"))
v = np.array([max(o["ear"]) for o in g if o["ear"]]); print("best side:", np.histogram(v, bins=[0, 2, 5, 8, 11, 14, 17, 20, 25, 30, 40, 60, 100]))
caps = {o["id"] for o in g if o["type"] == "p" and ((8672 <= o["x"] <= 8700 and 1260 < o["y"] < 4400) or (8585 <= o["x"] <= 8607 and 1280 < o["y"] < 4345))}
print("known capacitors:", len(caps), np.histogram([max(o["ear"]) for o in g if o["id"] in caps], bins=[0, 2, 5, 8, 11, 14, 17, 20, 25, 30, 40, 60, 100])[0]); print([(o["id"], o["ear"]) for o in g if o["id"] in caps and max(o["ear"]) > 8])
