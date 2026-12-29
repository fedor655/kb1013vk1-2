"""xgal.py <work> <xgap.json> <filter-expr> <out-prefix> [per=24] [half=28] [K=3] [cols=6]: gallery of xgap groups on the
metal photo (gm.npy), net a outlined red, net b green; each cell labelled with its index in the filtered list."""
import sys, os, json
import numpy as np, cv2
work, cj, fx, pre = sys.argv[1:5]
opt = dict(x.split("=", 1) for x in sys.argv[5:] if "=" in x)
per, hw, K, cols = int(opt.get("per", 24)), int(opt.get("half", 28)), int(opt.get("K", 3)), int(opt.get("cols", 6))
R = [r for r in json.load(open(cj)) if eval(fx)]
G = np.load(os.path.join(work, "gm.npy"), mmap_mode="r"); M = np.load(os.path.join(work, "gnetM.npy"), mmap_mode="r")
json.dump(R, open(pre + "_list.json", "w"))
for p0 in range(0, len(R), per):
    cells = []
    for i in range(p0, min(len(R), p0 + per)):
        r = R[i]; x, y = int(r["x"]), int(r["y"])
        im = np.ascontiguousarray(G[y - hw:y + hw, x - hw:x + hw][:, :, ::-1]).copy()
        m = np.asarray(M[y - hw:y + hw, x - hw:x + hw])
        im = cv2.resize(im, None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC)
        for n, col in ((r["a"], (0, 0, 255)), (r["b"], (0, 220, 0))):
            mk = cv2.resize((m == n).astype(np.uint8), None, fx=K, fy=K, interpolation=cv2.INTER_NEAREST)
            cnt, _ = cv2.findContours(mk, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
            cv2.drawContours(im, cnt, -1, col, 1)
        cv2.putText(im, f"{i} c{r.get('con',0)}", (3, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 2)
        cv2.putText(im, f"{i} c{r.get('con',0)}", (3, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 1)
        cells.append(cv2.copyMakeBorder(im, 2, 2, 2, 2, cv2.BORDER_CONSTANT, value=(255, 255, 255)))
    while len(cells) % cols: cells.append(np.full_like(cells[0], 255))
    rows = [np.hstack(cells[k:k + cols]) for k in range(0, len(cells), cols)]
    out = f"{pre}_{p0 // per}.png"; cv2.imwrite(out, np.vstack(rows)); print(out, len(cells))
