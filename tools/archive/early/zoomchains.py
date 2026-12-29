import sys, json, numpy as np, cv2
work, gridf, c0, c1, y0, y1, K, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6]), int(sys.argv[7]), sys.argv[8]
g = json.load(open(gridf)); cr = g["crossings"]
nm = np.load(work + "/full/nm.npy", mmap_mode="r")
x0 = int(cr[0][c0][0]) - 12; x1 = int(cr[0][c1][0]) + 12
img = cv2.resize(np.ascontiguousarray(nm[y0:y1, x0:x1]), None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC)
for c in range(c0, c1 + 1):
    X = int((cr[0][c][0] - x0) * K)
    cv2.line(img, (X, img.shape[0] - 14), (X, img.shape[0] - 1), (0, 0, 0), 1)
    cv2.putText(img, str(c % 30), (X - 7, img.shape[0] - 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 2)
    cv2.putText(img, str(c % 30), (X - 7, img.shape[0] - 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
for gy in range((y0 // 10 + 1) * 10, y1, 10):
    Y = (gy - y0) * K; cv2.line(img, (0, Y), (10, Y), (0, 0, 255), 2)
    cv2.putText(img, str(gy), (12, Y + 5), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 255), 1)
for gx in range((x0 // 10 + 1) * 10, x1, 10):
    X = (gx - x0) * K; cv2.line(img, (X, 0), (X, 8), (0, 0, 255), 2)
    if gx % 50 == 0: cv2.putText(img, str(gx), (X + 2, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 255), 1)
cv2.imwrite(out, img); print(img.shape, x0, x1)
