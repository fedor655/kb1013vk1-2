"""Cut aligned crops from the no-metal and metal 10x mosaics.

Coordinates are in the no-metal image frame. The metal image is warped into that
frame with H (metal -> no-metal homography).

Usage:
  python -I crop_pair.py <nometal.jpg> <metal.jpg> <H.npy> <regions.json> <out_dir>
regions.json: [{"name": "ram", "x": 3600, "y": 1900, "w": 700, "h": 500}, ...]
For each region writes <name>_nm.png, <name>_m.png and <name>_pair.png (side by side).
"""
import sys, os, json, gc
import numpy as np
import cv2

nm_path, m_path, H_path, reg_path, out = sys.argv[1:6]
os.makedirs(out, exist_ok=True)
H = np.load(H_path)
regions = json.load(open(reg_path, encoding="utf-8"))

# --- no-metal crops (plain crop) ---
img = cv2.imread(nm_path, cv2.IMREAD_COLOR)
for r in regions:
    x, y, w, h = r["x"], r["y"], r["w"], r["h"]
    cv2.imwrite(os.path.join(out, r["name"] + "_nm.png"), img[y:y + h, x:x + w])
del img; gc.collect()

# --- metal crops (warped into the no-metal frame) ---
img = cv2.imread(m_path, cv2.IMREAD_COLOR)
Hinv = np.linalg.inv(H)
for r in regions:
    x, y, w, h = r["x"], r["y"], r["w"], r["h"]
    corners = np.float32([[x, y], [x + w, y], [x, y + h], [x + w, y + h]]).reshape(-1, 1, 2)
    src = cv2.perspectiveTransform(corners, Hinv).reshape(-1, 2)
    m = 16
    sx0 = int(max(0, np.floor(src[:, 0].min()) - m)); sy0 = int(max(0, np.floor(src[:, 1].min()) - m))
    sx1 = int(min(img.shape[1], np.ceil(src[:, 0].max()) + m)); sy1 = int(min(img.shape[0], np.ceil(src[:, 1].max()) + m))
    sub = img[sy0:sy1, sx0:sx1]
    # map: sub coords -> metal coords -> no-metal coords -> crop coords
    T_sub = np.array([[1, 0, sx0], [0, 1, sy0], [0, 0, 1]], float)
    T_out = np.array([[1, 0, -x], [0, 1, -y], [0, 0, 1]], float)
    M = T_out @ H @ T_sub
    warped = cv2.warpPerspective(sub, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT)
    cv2.imwrite(os.path.join(out, r["name"] + "_m.png"), warped)
del img; gc.collect()

for r in regions:
    a = cv2.imread(os.path.join(out, r["name"] + "_nm.png"))
    b = cv2.imread(os.path.join(out, r["name"] + "_m.png"))
    sep = np.full((a.shape[0], 6, 3), 255, np.uint8)
    cv2.imwrite(os.path.join(out, r["name"] + "_pair.png"), np.hstack([a, sep, b]))
print("done", [r["name"] for r in regions])
