# render tree region above a group's chains with chain numbers marked at the bottom
import sys, json, numpy as np, cv2
work, gridf, grp, half, K, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4], int(sys.argv[5]), sys.argv[6]
layer = sys.argv[7] if len(sys.argv) > 7 else "nm"
g = json.load(open(gridf)); cr = g["crossings"]
c0, c1 = (30 * grp, 30 * grp + 15) if half == "L" else (30 * grp + 15, 30 * grp + 29)
x0 = int(cr[0][c0][0]) - 20; x1 = int(cr[0][c1][0]) + 20
y1 = int(cr[0][c0][1]) - 60; y0 = y1 - 260
nm = np.load(work + "/full/nm.npy", mmap_mode="r")
if layer == "nm":
    A = np.ascontiguousarray(nm[y0:y1, x0:x1])
else:
    m = np.load(work + "/full/m.npy", mmap_mode="r"); H = np.load(work + "/H_global.npy")
    corners = np.float32([[x0, y0], [x1, y0], [x0, y1], [x1, y1]]).reshape(-1, 1, 2)
    src = cv2.perspectiveTransform(corners, np.linalg.inv(H)).reshape(-1, 2)
    sx0, sy0 = int(src[:, 0].min() - 50), int(src[:, 1].min() - 50); sx1, sy1 = int(src[:, 0].max() + 50), int(src[:, 1].max() + 50)
    sub = np.ascontiguousarray(m[sy0:sy1, sx0:sx1])
    T = np.array([[1, 0, -x0], [0, 1, -y0], [0, 0, 1]], float); Ts = np.array([[1, 0, sx0], [0, 1, sy0], [0, 0, 1]], float)
    A = cv2.warpPerspective(sub, T @ H @ Ts, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR)
img = cv2.resize(A, None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC)
for c in range(c0, c1 + 1):
    X = int((cr[0][c][0] - x0) * K)
    cv2.putText(img, str(c % 30), (X - 7, img.shape[0] - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2)
    cv2.putText(img, str(c % 30), (X - 7, img.shape[0] - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
for gy in range((y0 // 10 + 1) * 10, y1, 10):
    Y = (gy - y0) * K; cv2.line(img, (0, Y), (8, Y), (0, 0, 255), 1)
    if gy % 20 == 0: cv2.putText(img, str(gy), (10, Y + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 255), 1)
cv2.imwrite(out, img); print(img.shape, x0, y0, x1, y1)
