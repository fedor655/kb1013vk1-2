import sys, json, numpy as np, cv2
o = json.load(open("../out/ring.json")); K = ("top", "bottom", "left", "right")
f = sorted([q for q in o if max(q[k][1] for k in K) >= 90], key=lambda q: (q["y"] // 200, q["x"])); json.dump(f, open("../out/ringf.json", "w"))
print(len(f)); nm = np.load("full/nm.npy", mmap_mode="r"); gm = np.load("gm.npy", mmap_mode="r"); H, W = nm.shape[:2]
half, z, cols, per = 24, 3, 10, 60
for p in range(0, len(f), per):
    cells = []
    for i, q in enumerate(f[p:p + per]):
        x, y = int(q["x"]), int(q["y"]); im = []
        for src in (nm, gm):
            a = np.zeros((2 * half, 2 * half, 3), np.uint8); ya, xa = max(0, y - half), max(0, x - half); b = np.asarray(src[ya:y + half, xa:x + half]); a[ya - (y - half):ya - (y - half) + b.shape[0], xa - (x - half):xa - (x - half) + b.shape[1]] = b
            im.append(cv2.resize(a, None, fx=z, fy=z, interpolation=cv2.INTER_CUBIC))
        a = np.vstack(im); s = 2 * half * z
        op = "".join(c for c, k in zip("TBLR", K) if q[k][1] >= 90)
        cv2.rectangle(a, (0, 0), (s - 1, 15), (0, 0, 0), -1); cv2.putText(a, f"{p + i} {q['w']}x{q['h']} {op}", (2, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 255, 255), 1, cv2.LINE_AA)
        a[:, -2:] = 255; a[-2:] = 255; cells.append(a)
    while len(cells) % cols: cells.append(np.zeros_like(cells[0]))
    cv2.imwrite(f"../out/ring{p // per}.png", np.vstack([np.hstack(cells[r:r + cols]) for r in range(0, len(cells), cols)]))
for i, q in enumerate(f): print(i, q["x"], q["y"], f"{q['w']}x{q['h']}", "nd", q["nd"], "".join(c for c, k in zip("TBLR", K) if q[k][1] >= 90), end=" | ")
