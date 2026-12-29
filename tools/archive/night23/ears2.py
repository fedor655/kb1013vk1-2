import json, sys, numpy as np, cv2, collections
nm = np.load("full/nm.npy", mmap_mode="r"); g = [o for o in json.load(open("../out/gatechk.json")) if "bad" not in o]; H, W = nm.shape[:2]; R = 34
def side(P, e):
    """ear / clean / unclear for one side of the window: what follows the dark frame going outwards"""
    n = len(P); i = e
    while i < n and P[i] >= 75: i += 1
    while i < n and P[i] < 85: i += 1
    if i > n - 10: return "?", 0
    seg = P[i:i + 9]; dip = 0
    for j in range(1, 7):
        if seg[j] <= seg[j - 1] and seg[j] <= seg[j + 1]:
            dip = max(dip, min(max(seg[:j]) - seg[j], max(seg[j + 1:j + 5]) - seg[j]))
    if dip >= 12: return "ear", dip
    if seg[2:8].min() >= 105 and dip < 6: return "clean", dip
    return "?", dip
for o in g:
    x, y = int(round(o["x"])), int(round(o["y"]))
    if not (R < x < W - R and R < y < H - R): o["s"] = ["?", "?"]; continue
    L = cv2.cvtColor(np.ascontiguousarray(nm[y - R:y + R + 1, x - R:x + R + 1]), cv2.COLOR_BGR2LAB)[..., 0].astype(float); s = {"-": [], "+": []}
    ho = o["orient"] == "h"; a, b = (o["core"][0], o["core"][2]) if ho else (o["core"][1], o["core"][3]); lo, hi = (o["core"][1], o["core"][3]) if ho else (o["core"][0], o["core"][2])
    for m in sorted({(a + b) // 2, a + (b - a) // 4, b - (b - a) // 4}):
        P = L[:, R + m - 1:R + m + 2].mean(1) if ho else L[R + m - 1:R + m + 2].mean(0)
        s["-"].append(side(P[R::-1], max(0, -lo))[0]); s["+"].append(side(P[R:], max(0, hi))[0])
    o["s"] = ["ear" if "ear" in v else ("clean" if v.count("clean") * 2 > len(v) else "?") for v in (s["-"], s["+"])]
json.dump(g, open("../out/ears2.json", "w"))
c = collections.Counter("/".join(sorted(o["s"])) for o in g); print(c)
caps = {o["id"] for o in g if o["type"] == "p" and ((8672 <= o["x"] <= 8700 and 1260 < o["y"] < 4400) or (8585 <= o["x"] <= 8607 and 1280 < o["y"] < 4345))}
print("known capacitors", collections.Counter("/".join(sorted(o["s"])) for o in g if o["id"] in caps))
sus = [o for o in g if "clean" in o["s"] and o["id"] not in caps]; print(len(sus), "suspects outside the known ones;", collections.Counter((o["type"], "/".join(sorted(o["s"]))) for o in sus))
print("by tile kind", collections.Counter(str(o["tile"]).split(":")[-1] if ":" in str(o["tile"]) else ("manual" if o["tile"] == "manual" else "plain") for o in sus))
json.dump(sus, open("../out/capsus.json", "w"))
