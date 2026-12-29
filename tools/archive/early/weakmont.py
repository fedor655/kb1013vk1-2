# montage of uncertain ROM cells: 3 rows (above/cell/below) x 3 chains context, enlarged; label index
import sys, json, numpy as np, cv2
P = sys.argv[1]; out = sys.argv[2]
g = json.load(open(P + "/chip/rom/rom_grid.json")); ry = np.array(g["row_y_rot"]); ry[0] = 136
cx = np.array(g["chain_x_rot"])
rot = cv2.imread("work/rom_rot.png")
mc = np.load("work/rom_mins_comb.npy"); m6 = np.load("work/rom_mins_v3.npy"); m4 = np.load("work/rom_mins_sh4.npy")
b = np.load("work/rom_bits_v3.npy"); cen = np.load("work/rom_cen.npy")
mask = np.ones((63, 240), bool); mask[:, 16::30] = False
if len(sys.argv) > 3:
    cells = [tuple(int(v, 16) if k == 0 else int(v) for k, v in enumerate(s.split(":"))) for s in sys.argv[3].split(",")]
else:
    cells = [(r, c) for r, c in zip(*np.nonzero(((mc >= 50) & (mc < 140)) & mask))]
    cells.sort(key=lambda rc: abs(mc[rc] - 95))
K = 3; tiles = []; info = []
for i, (r, c) in enumerate(cells):
    y = int(ry[r]); x = int(round(cx[c]))
    crop = rot[max(0, y - 30):y + 31, x - 26:x + 27].copy()
    if crop.shape[0] < 61: crop = cv2.copyMakeBorder(crop, 61 - crop.shape[0], 0, 0, 0, cv2.BORDER_CONSTANT)
    crop = cv2.resize(crop, None, fx=K, fy=K, interpolation=cv2.INTER_NEAREST)
    h, w = crop.shape[:2]
    cv2.line(crop, (0, 30 * K), (8, 30 * K), (0, 0, 255), 2); cv2.line(crop, (w - 9, 30 * K), (w - 1, 30 * K), (0, 0, 255), 2)
    lab = np.full((22, w, 3), 255, np.uint8)
    cv2.putText(lab, f"{i}:{m6[r, c]:.0f}/{m4[r, c]:.0f} b{b[r, c]}", (2, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
    tiles.append(np.vstack([lab, crop])); info.append(f"{i}: r{r:02X} c{c} j{c % 30:02d} g{c // 30} m6={m6[r, c]:.0f} m4={m4[r, c]:.0f} cen={cen[r, c]:.0f} bit={b[r, c]}")
COLS = 11
rows = []
for k in range(0, len(tiles), COLS):
    row = tiles[k:k + COLS]
    while len(row) < COLS: row.append(np.full_like(tiles[0], 255))
    rows.append(np.hstack([np.pad(t, ((0, 0), (0, 4), (0, 0)), constant_values=255) for t in row]))
cv2.imwrite(out, np.vstack(rows)); print("\n".join(info))
