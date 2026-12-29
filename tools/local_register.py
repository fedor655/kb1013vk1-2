"""Refine metal->no-metal alignment for one region and cut the aligned pilot crops.

Usage:
  python -I local_register.py <nometal.jpg> <metal.jpg> <H_global.npy> x y w h <out_dir>
(x, y, w, h) is the region in no-metal pixel coordinates.

Steps: warp metal by the global homography into the region (with a margin),
then estimate a residual affine with SIFT on gradient images (RANSAC), then
polish it with ECC on gradient images. Writes nm.png, m.png (aligned), the
composite homography H_local.npy (metal -> no-metal, full-res coords) and an
edge-overlay check image.
"""
import sys, os, gc
import numpy as np
import cv2

nm_path, m_path, H_path = sys.argv[1:4]
x, y, w, h = map(int, sys.argv[4:8])
out = sys.argv[8]
os.makedirs(out, exist_ok=True)
H = np.load(H_path)
MARGIN = 120
X0, Y0, W0, H0 = x - MARGIN, y - MARGIN, w + 2 * MARGIN, h + 2 * MARGIN

img = cv2.imread(nm_path, cv2.IMREAD_COLOR)
nm = img[Y0:Y0 + H0, X0:X0 + W0].copy()
del img; gc.collect()

img = cv2.imread(m_path, cv2.IMREAD_COLOR)
def warp_metal(Hm, X, Y, W, Hh):
    Hinv = np.linalg.inv(Hm)
    corners = np.float32([[X, Y], [X + W, Y], [X, Y + Hh], [X + W, Y + Hh]]).reshape(-1, 1, 2)
    src = cv2.perspectiveTransform(corners, Hinv).reshape(-1, 2)
    sx0 = int(max(0, src[:, 0].min() - 40)); sy0 = int(max(0, src[:, 1].min() - 40))
    sx1 = int(min(img.shape[1], src[:, 0].max() + 40)); sy1 = int(min(img.shape[0], src[:, 1].max() + 40))
    sub = img[sy0:sy1, sx0:sx1]
    T_sub = np.array([[1, 0, sx0], [0, 1, sy0], [0, 0, 1]], float)
    T_out = np.array([[1, 0, -X], [0, 1, -Y], [0, 0, 1]], float)
    return cv2.warpPerspective(sub, T_out @ Hm @ T_sub, (W, Hh), flags=cv2.INTER_CUBIC)

m0 = warp_metal(H, X0, Y0, W0, H0)

def grad(im):
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    g = cv2.GaussianBlur(g, (5, 5), 0).astype(np.float32)
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0); gy = cv2.Sobel(g, cv2.CV_32F, 0, 1)
    mag = cv2.magnitude(gx, gy)
    return mag / (np.percentile(mag, 99) + 1e-6)

ga, gb = grad(m0), grad(nm)

# 1) SIFT on gradient images
sift = cv2.SIFT_create(nfeatures=8000)
u8 = lambda g: np.clip(g * 255, 0, 255).astype(np.uint8)
ka, da = sift.detectAndCompute(u8(ga), None)
kb, db = sift.detectAndCompute(u8(gb), None)
A = np.eye(2, 3, dtype=np.float32)
if da is not None and db is not None and len(ka) > 10 and len(kb) > 10:
    mt = cv2.BFMatcher(cv2.NORM_L2).knnMatch(da, db, k=2)
    good = [p[0] for p in mt if len(p) == 2 and p[0].distance < 0.8 * p[1].distance]
    pa = np.float32([ka[g.queryIdx].pt for g in good]); pb = np.float32([kb[g.trainIdx].pt for g in good])
    # keep only near-identity matches (global H is already close)
    d = np.linalg.norm(pa - pb, axis=1); keep = d < 25
    pa, pb = pa[keep], pb[keep]
    if len(pa) >= 6:
        A2, inl = cv2.estimateAffine2D(pa, pb, method=cv2.RANSAC, ransacReprojThreshold=2.0)
        if A2 is not None:
            A = A2.astype(np.float32)
            print(f"SIFT: matches {len(good)} near {len(pa)} inliers {int(inl.sum())}")
print("SIFT affine:\n", A)

# 2) ECC polish
try:
    crit = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 300, 1e-6)
    cc, A = cv2.findTransformECC(gb.astype(np.float32), ga.astype(np.float32), A, cv2.MOTION_AFFINE, crit, None, 5)
    print("ECC cc", cc)
except cv2.error as e:
    print("ECC failed:", e)
print("final residual affine:\n", A)

# composite homography in full-res coordinates: metal -> no-metal
Ahom = np.vstack([A, [0, 0, 1]]).astype(float)   # maps m0-crop coords -> nm-crop coords
T = np.array([[1, 0, X0], [0, 1, Y0], [0, 0, 1]], float); Ti = np.linalg.inv(T)
H_local = T @ Ahom @ Ti @ H
np.save(os.path.join(out, "H_local.npy"), H_local)

m_al = warp_metal(H_local, x, y, w, h)
del img; gc.collect()
nm_c = nm[MARGIN:MARGIN + h, MARGIN:MARGIN + w]
cv2.imwrite(os.path.join(out, "nm.png"), nm_c)
cv2.imwrite(os.path.join(out, "m.png"), m_al)

# check: metal edges (red) over no-metal
e = cv2.Canny(cv2.GaussianBlur(cv2.cvtColor(m_al, cv2.COLOR_BGR2GRAY), (5, 5), 0), 40, 100)
chk = nm_c.copy(); chk[e > 0] = (0, 0, 255)
cv2.imwrite(os.path.join(out, "check_edges.png"), chk)
print("region", x, y, w, h, "written to", out)
