import sys, json, numpy as np, cv2
work, gridf, c0, c1, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
g = json.load(open(gridf)); cr = g["crossings"]
nm = np.load(work + "/full/nm.npy", mmap_mode="r")
x0 = int(cr[0][c0][0]) - 12; x1 = int(cr[0][c1][0]) + 12
yb = int(min(cr[0][c][1] for c in range(c0, c1 + 1)))
y0, y1 = yb - 110, yb + 40
K = int(sys.argv[6]) if len(sys.argv) > 6 else 3
img = cv2.resize(np.ascontiguousarray(nm[y0:y1, x0:x1]), None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC)
for c in range(c0, c1 + 1):
    x, y = cr[0][c]
    X = int((x - x0) * K)
    for dy, col in ((-61, (0, 0, 255)), (-24, (255, 0, 0)), (0, (0, 200, 0))):
        Y = int((y + dy - y0) * K); cv2.circle(img, (X, Y), 4, col, 1)
    cv2.putText(img, str(c % 30), (X - 6, img.shape[0] - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)
for gy in range((y0 // 10 + 1) * 10, y1, 10):
    Y = (gy - y0) * K; cv2.putText(img, str(gy), (2, Y + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 0, 255), 1)
cv2.imwrite(out, img); print(img.shape, x0, y0)
