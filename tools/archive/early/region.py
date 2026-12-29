# crop a global region from both layers (metal warped with H_global) -> stacked image
import sys, numpy as np, cv2
work, x0, y0, x1, y1, sc, out = sys.argv[1], *map(int, sys.argv[2:6]), float(sys.argv[6]), sys.argv[7]
nm = np.load(work + "/full/nm.npy", mmap_mode="r"); m = np.load(work + "/full/m.npy", mmap_mode="r")
H = np.load(work + "/H_global.npy")
A = np.ascontiguousarray(nm[y0:y1, x0:x1])
T = np.array([[1, 0, -x0], [0, 1, -y0], [0, 0, 1]], float)
B = cv2.warpPerspective(np.ascontiguousarray(m), T @ H, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR) if m.shape[0] * m.shape[1] < 2e8 else None
if B is None:
    corners = np.float32([[x0, y0], [x1, y0], [x0, y1], [x1, y1]]).reshape(-1, 1, 2)
    src = cv2.perspectiveTransform(corners, np.linalg.inv(H)).reshape(-1, 2)
    sx0, sy0 = int(max(0, src[:, 0].min() - 50)), int(max(0, src[:, 1].min() - 50))
    sx1, sy1 = int(min(m.shape[1], src[:, 0].max() + 50)), int(min(m.shape[0], src[:, 1].max() + 50))
    sub = np.ascontiguousarray(m[sy0:sy1, sx0:sx1])
    Ts = np.array([[1, 0, sx0], [0, 1, sy0], [0, 0, 1]], float)
    B = cv2.warpPerspective(sub, T @ H @ Ts, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR)
def lab(img):
    img = cv2.resize(img, None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA if sc < 1 else cv2.INTER_CUBIC)
    st = 100 if sc < 0.6 else 50 if sc < 2 else 10
    for gx in range((x0 // st + 1) * st, x1, st):
        X = int((gx - x0) * sc); cv2.line(img, (X, 0), (X, 6), (0, 0, 255), 1)
        if gx % (st * 2) == 0: cv2.putText(img, str(gx), (X + 2, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 0, 255), 1)
    for gy in range((y0 // st + 1) * st, y1, st):
        Y = int((gy - y0) * sc); cv2.line(img, (0, Y), (6, Y), (0, 0, 255), 1)
        cv2.putText(img, str(gy), (8, Y + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 0, 255), 1)
    return img
a, b = lab(A.copy()), lab(B.copy())
st = np.vstack([a, np.full((4, a.shape[1], 3), 255, np.uint8), b]) if "--v" in sys.argv else np.hstack([a, np.full((a.shape[0], 4, 3), 255, np.uint8), b])
cv2.imwrite(out, st)
print(st.shape)
