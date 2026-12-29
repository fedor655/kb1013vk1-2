import sys, numpy as np, cv2, json
work, x0, y0, x1, y1, sc, out = sys.argv[1], *map(int, sys.argv[2:6]), float(sys.argv[6]), sys.argv[7]
layer = sys.argv[8] if len(sys.argv) > 8 else "nm"
grid = json.load(open(sys.argv[9])) if len(sys.argv) > 9 else None
nm = np.load(work + "/full/nm.npy", mmap_mode="r")
if layer == "nm": A = np.ascontiguousarray(nm[y0:y1, x0:x1])
else:
    m = np.load(work + "/full/m.npy", mmap_mode="r"); H = np.load(work + "/H_global.npy")
    corners = np.float32([[x0, y0], [x1, y0], [x0, y1], [x1, y1]]).reshape(-1, 1, 2)
    src = cv2.perspectiveTransform(corners, np.linalg.inv(H)).reshape(-1, 2)
    sx0, sy0 = int(src[:, 0].min() - 50), int(src[:, 1].min() - 50); sx1, sy1 = int(src[:, 0].max() + 50), int(src[:, 1].max() + 50)
    sub = np.ascontiguousarray(m[sy0:sy1, sx0:sx1])
    T = np.array([[1, 0, -x0], [0, 1, -y0], [0, 0, 1]], float); Ts = np.array([[1, 0, sx0], [0, 1, sy0], [0, 0, 1]], float)
    A = cv2.warpPerspective(sub, T @ H @ Ts, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR)
img = cv2.resize(A, None, fx=sc, fy=sc, interpolation=cv2.INTER_CUBIC)
for gx in range((x0 // 10 + 1) * 10, x1, 10):
    X = int((gx - x0) * sc); cv2.line(img, (X, 0), (X, 5), (0, 0, 255), 1)
    if gx % 20 == 0: cv2.putText(img, str(gx), (X + 2, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 255), 1)
for gy in range((y0 // 10 + 1) * 10, y1, 10):
    Y = int((gy - y0) * sc); cv2.line(img, (0, Y), (5, Y), (0, 0, 255), 1)
    if gy % 20 == 0: cv2.putText(img, str(gy), (7, Y + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 255), 1)
if grid:
    cr = grid["crossings"]
    for c in range(240):
        X = int((cr[0][c][0] - x0) * sc)
        if 0 <= X < img.shape[1]:
            cv2.putText(img, f"j{c % 30}", (X - 8, img.shape[0] - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 2)
            cv2.putText(img, f"j{c % 30}", (X - 8, img.shape[0] - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 1)
cv2.imwrite(out, img); print(img.shape)
