import json, sys, numpy as np, cv2
nm = np.load("full/nm.npy", mmap_mode="r"); g = {o["id"]: o for o in json.load(open("../out/gatechk.json"))}
def prof(o, R=26):
    x, y = int(round(o["x"])), int(round(o["y"])); L = cv2.cvtColor(np.ascontiguousarray(nm[y - R:y + R + 1, x - R:x + R + 1]), cv2.COLOR_BGR2LAB)[..., 0].astype(float)
    a, b = (o["core"][0], o["core"][2]) if o["orient"] == "h" else (o["core"][1], o["core"][3]); m = (a + b) // 2
    P = L[:, R + m - 1:R + m + 2].mean(1) if o["orient"] == "h" else L[R + m - 1:R + m + 2].mean(0)
    return P[R::-1], P[R:]
for i in [int(v) for v in sys.argv[1:]]:
    o = g[i]; u, d = prof(o); print(i, o["type"], o["orient"], o["core"]); print("   up  ", " ".join(f"{v:3.0f}" for v in u)); print("   down", " ".join(f"{v:3.0f}" for v in d))
