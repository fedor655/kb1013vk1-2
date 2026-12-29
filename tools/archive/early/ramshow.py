import sys, numpy as np, cv2
sys.path.insert(0, sys.argv[1]); import ramtpl as R
work, out = sys.argv[2], sys.argv[3]; x0, y0, x1, y1, K = map(int, sys.argv[4:9])
A = np.load(work + '/full/nm.npy', mmap_mode='r')
im = cv2.resize(np.ascontiguousarray(A[y0:y1, x0:x1]), None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC)
col = {'n': (0, 200, 0), 'p': (255, 0, 255)}
for k in range(R.KMIN, R.KMAX + 1):
    for r in range(0, R.RMAX + 1):
        for side, half, x, y, ty, orr, gn, sn, dn in R.T_CELL:
            row = 2 * r + 1 if half == 'lo' else 2 * r
            if row > 12: continue
            if side == 'A' and not (-1 <= k <= 8): continue
            if side in ('B', 'Bn') and not (-2 <= k <= 7): continue
            ox, oy = R.origin(k + 1, r) if side == 'Bn' else R.origin(k, r)
            X, Y = ox + x, oy + y
            if x0 <= X < x1 and y0 <= Y < y1:
                p = (int((X - x0) * K), int((Y - y0) * K))
                cv2.circle(im, p, 5, col[ty], 2)
                cv2.putText(im, gn, (p[0] + 6, p[1] - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.3, (255, 255, 255), 1)
cv2.imwrite(out, im); print(im.shape)
