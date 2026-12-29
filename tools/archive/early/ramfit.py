import numpy as np, cv2, json, sys
work = sys.argv[1]
A = np.load(work + '/full/nm.npy', mmap_mode='r')
T = cv2.imread(work + '/ramavg/nm.png')
def gray(a): return cv2.cvtColor(np.ascontiguousarray(a), cv2.COLOR_BGR2LAB)[:, :, 0].astype(np.float32)
Tc = gray(T)[12:203, 12:404]          # 191 x 392 core, local (12,12)
M = 16
res = {}
for r in range(-1, 8):
    row = []
    for k in range(-2, 10):
        gx, gy = 3098 + 392 * k, 1581 + 191 * r
        c = gray(A[gy - M:gy + 191 + M, gx - M:gx + 392 + M])
        s = cv2.matchTemplate(c, Tc, cv2.TM_CCOEFF_NORMED)
        _, mx, _, loc = cv2.minMaxLoc(s)
        dx, dy = loc[0] - M, loc[1] - M
        res[f'{k},{r}'] = (dx, dy, round(float(mx), 3))
        row.append(f'{mx:4.2f}({dx:+d},{dy:+d})')
    print(f'r{r:2d} ' + ' '.join(row))
json.dump(res, open(work + '/ramavg/fit.json', 'w'))
