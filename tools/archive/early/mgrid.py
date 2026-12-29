"""mgrid.py <work> out.png K hw hh x:y[:label] ... : grid of metal-photo crops (gm.npy) centred on the points,
half-width hw, half-height hh, zoom K; red tick at the centre; extracted metal net boundaries (gnetM) in thin blue."""
import sys, os
import numpy as np, cv2
w, out, K, hw, hh = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
gm = np.load(os.path.join(w, "gm.npy"), mmap_mode="r"); gM = np.load(os.path.join(w, "gnetM.npy"), mmap_mode="r")
tiles = []
for a in sys.argv[6:]:
    p = a.split(":"); x, y = int(p[0]), int(p[1]); lab = p[2] if len(p) > 2 else f"{x},{y}"
    im = np.ascontiguousarray(gm[y - hh:y + hh, x - hw:x + hw]).copy()
    nn = np.asarray(gM[y - hh:y + hh, x - hw:x + hw])
    edge = np.zeros(nn.shape, bool)
    edge[:, 1:] |= nn[:, 1:] != nn[:, :-1]; edge[1:, :] |= nn[1:, :] != nn[:-1, :]
    im = cv2.resize(im, None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC)
    e = cv2.resize(edge.astype(np.uint8), None, fx=K, fy=K, interpolation=cv2.INTER_NEAREST).astype(bool)
    im[e] = (255, 120, 0)
    cv2.line(im, (hw * K, hh * K - 6), (hw * K, hh * K + 6), (0, 0, 255), 1)
    cv2.line(im, (hw * K - 6, hh * K), (hw * K + 6, hh * K), (0, 0, 255), 1)
    cv2.putText(im, lab, (3, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 255), 1)
    tiles.append(cv2.copyMakeBorder(im, 2, 2, 2, 2, cv2.BORDER_CONSTANT, value=(255, 255, 255)))
cols = 3
rows = [np.hstack(tiles[i:i + cols] + [np.zeros_like(tiles[0])] * (cols - len(tiles[i:i + cols]))) for i in range(0, len(tiles), cols)]
cv2.imwrite(out, np.vstack(rows)); print(out)
