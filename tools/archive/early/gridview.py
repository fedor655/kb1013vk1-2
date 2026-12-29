import sys, cv2, numpy as np
# gridview.py img out x0 y0 x1 y1 K [step]
img = cv2.imread(sys.argv[1]); out = sys.argv[2]
x0, y0, x1, y1, K = map(int, sys.argv[3:8]); step = int(sys.argv[8]) if len(sys.argv) > 8 else 10
c = img[y0:y1, x0:x1]
c = cv2.resize(c, None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC)
H, W = c.shape[:2]
pad = 28
o = np.full((H + pad, W + pad, 3), 255, np.uint8); o[pad:, pad:] = c
for x in range((x0 // step) * step, x1 + 1, step):
    if x < x0: continue
    X = pad + (x - x0) * K
    col = (0, 0, 255) if x % (step * 2) == 0 else (0, 160, 255)
    cv2.line(o, (X, pad), (X, pad + H), col, 1)
    if x % (step * 2) == 0: cv2.putText(o, str(x), (X - 10, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 0), 1)
for y in range((y0 // step) * step, y1 + 1, step):
    if y < y0: continue
    Y = pad + (y - y0) * K
    col = (0, 0, 255) if y % (step * 2) == 0 else (0, 160, 255)
    cv2.line(o, (pad, Y), (pad + W, Y), col, 1)
    if y % (step * 2) == 0: cv2.putText(o, str(y), (1, Y + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 0, 0), 1)
cv2.imwrite(out, o)
