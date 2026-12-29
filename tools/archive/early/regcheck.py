"""regcheck.py <tile dir> [block] : local shift between the no-metal and metal photos (dark outline maps,
phase correlation per block) - how well the two photos are registered across the tile"""
import sys, os, numpy as np, cv2
d = sys.argv[1]; B = int(sys.argv[2]) if len(sys.argv) > 2 else 256
nm = cv2.imread(os.path.join(d, "nm.png")); m = cv2.imread(os.path.join(d, "m.png"))
L1 = cv2.cvtColor(nm, cv2.COLOR_BGR2LAB)[..., 0].astype(np.float32)
L2 = cv2.cvtColor(m, cv2.COLOR_BGR2LAB)[..., 0].astype(np.float32)
# outlines: dark thin lines -> high-pass of the inverted brightness
def edges(L):
    g = cv2.GaussianBlur(L, (0, 0), 1.0)
    bg = cv2.GaussianBlur(L, (0, 0), 6.0)
    return np.clip(bg - g, 0, None)
E1, E2 = edges(L1), edges(L2)
H, W = L1.shape
win = cv2.createHanningWindow((B, B), cv2.CV_32F)
print("block centre: dx dy (m relative to nm), response")
res = []
for y in range(0, H - B + 1, B // 2):
    row = []
    for x in range(0, W - B + 1, B // 2):
        a = E1[y:y + B, x:x + B]; b = E2[y:y + B, x:x + B]
        if a.std() < 1 or b.std() < 1: row.append("   --   "); continue
        (dx, dy), r = cv2.phaseCorrelate(a, b, win)
        res.append((x + B // 2, y + B // 2, dx, dy, r))
        row.append(f"{dx:+4.1f},{dy:+4.1f}")
    print(f"{y + B // 2:5d} " + " ".join(row))
r = np.array([(a[2], a[3]) for a in res if a[4] > 0.05])
print("median", np.median(r, axis=0).round(2), "spread (p10..p90) dx", np.percentile(r[:, 0], [10, 90]).round(2), "dy", np.percentile(r[:, 1], [10, 90]).round(2))
