"""Detect contact cuts and gate (thin-oxide) windows in a no-metal crop by
template matching.

Templates are built from a few hand-picked seed positions (refined by
cross-correlation and averaged), then matched over the whole crop on the L
channel. Gate templates come in two orientations (diffusion line vertical /
horizontal).

Usage: python -I windows_detect.py <nm.png> <seeds.json> <out_dir>
seeds.json: {"contact": [[x,y],...], "gate_v": [[x,y],...], "gate_h": [[x,y],...]}
(gate_h may be empty: it is then derived by rotating gate_v.)
Writes windows.json (detections) and windows_overlay.png.
"""
import sys, os, json
import numpy as np
import cv2

nm_path, seeds_path, out = sys.argv[1:4]
os.makedirs(out, exist_ok=True)
img = cv2.imread(nm_path)
L = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)[..., 0].astype(np.float32)
seeds = json.load(open(seeds_path, encoding="utf-8"))
R = 11  # template half-size -> 23x23

def patch(cx, cy, r=R):
    x, y = int(round(cx)), int(round(cy))
    if x - r < 0 or y - r < 0 or x + r + 1 > L.shape[1] or y + r + 1 > L.shape[0]:
        return None
    return L[y - r:y + r + 1, x - r:x + r + 1]

def build_template(pts):
    pts = [list(p) for p in pts]
    for it in range(3):
        ps = [patch(*p) for p in pts]
        ok = [i for i, p in enumerate(ps) if p is not None]
        tmpl = np.mean([ps[i] for i in ok], axis=0)
        # refine each seed: best shift within +-4 px against current template
        for i in ok:
            best, bxy = -2, (0, 0)
            for dy in range(-4, 5):
                for dx in range(-4, 5):
                    q = patch(pts[i][0] + dx, pts[i][1] + dy)
                    if q is None: continue
                    c = cv2.matchTemplate(q, tmpl.astype(np.float32), cv2.TM_CCOEFF_NORMED)[0, 0]
                    if c > best: best, bxy = c, (dx, dy)
            pts[i][0] += bxy[0]; pts[i][1] += bxy[1]
    ps = [patch(*p) for p in pts]
    tmpl = np.mean([p for p in ps if p is not None], axis=0).astype(np.float32)
    return tmpl, pts

templates = {}
for name in ("contact", "gate_v", "gate_h"):
    pts = seeds.get(name) or []
    if len(pts) >= 2:
        templates[name], _ = build_template(pts)
if "gate_h" not in templates and "gate_v" in templates:
    templates["gate_h"] = np.ascontiguousarray(np.rot90(templates["gate_v"]))
for k, t in templates.items():
    cv2.imwrite(os.path.join(out, f"tmpl_{k}.png"), cv2.resize(np.clip(t, 0, 255).astype(np.uint8), None, fx=8, fy=8, interpolation=cv2.INTER_NEAREST))

# match all templates; per pixel keep best score and label
H_, W_ = L.shape
scores = np.full((len(templates), H_, W_), -1.0, np.float32)
names = list(templates)
for i, k in enumerate(names):
    r = cv2.matchTemplate(L, templates[k], cv2.TM_CCOEFF_NORMED)
    scores[i, R:R + r.shape[0], R:R + r.shape[1]] = r
best = scores.max(0); lab = scores.argmax(0)
TH = float(seeds.get("threshold", 0.6))
# non-maximum suppression in a 13x13 window
mx = cv2.dilate(best, np.ones((13, 13), np.uint8))
ys, xs = np.where((best >= TH) & (best == mx))
dets = []
for y, x in zip(ys, xs):
    dets.append({"x": int(x), "y": int(y), "type": names[lab[y, x]], "score": round(float(best[y, x]), 3),
                 "scores": {n: round(float(scores[j, y, x]), 3) for j, n in enumerate(names)}})
dets.sort(key=lambda d: (d["y"], d["x"]))
for i, d in enumerate(dets): d["id"] = i
json.dump(dets, open(os.path.join(out, "windows.json"), "w"), indent=1)

col = {"contact": (0, 255, 255), "gate_v": (0, 0, 255), "gate_h": (255, 0, 255)}
ov = cv2.resize(img, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
for d in dets:
    c = col[d["type"]]
    cv2.rectangle(ov, (2 * d["x"] - 14, 2 * d["y"] - 14), (2 * d["x"] + 14, 2 * d["y"] + 14), c, 2)
    cv2.putText(ov, str(d["id"]), (2 * d["x"] + 15, 2 * d["y"] - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.45, c, 1)
cv2.imwrite(os.path.join(out, "windows_overlay.png"), ov)
from collections import Counter
print("detections:", len(dets), Counter(d["type"] for d in dets))
