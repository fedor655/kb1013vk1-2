"""Global registration of the metal (10x) image onto the no-metal (10x) image.

Usage: python -I register_global.py <nometal.jpg> <metal.jpg> <out_dir>
Writes H_global.npy (maps metal pixel coords -> no-metal pixel coords) and a
check image with both layers blended.
"""
import sys, os
import numpy as np
import cv2

nm_path, m_path, out = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(out, exist_ok=True)
DS = 8

def load_small(p):
    # decode directly at 1/8 scale (SIFT pyramids are memory hungry): the machine has little free memory
    sm = cv2.imread(p, cv2.IMREAD_REDUCED_GRAYSCALE_8)
    full = (sm.shape[0] * DS, sm.shape[1] * DS)
    return sm, full

nm, nm_full = load_small(nm_path)
m, m_full = load_small(m_path)
print("nometal", nm_full, "metal", m_full)

# Gradient-magnitude images: both layers share edges of diffusion/contacts/pads
def grad(im):
    im = cv2.GaussianBlur(im, (3, 3), 0).astype(np.float32)
    gx = cv2.Sobel(im, cv2.CV_32F, 1, 0)
    gy = cv2.Sobel(im, cv2.CV_32F, 0, 1)
    g = cv2.magnitude(gx, gy)
    g = np.clip(g / np.percentile(g, 99.5) * 255, 0, 255).astype(np.uint8)
    return g

sift = cv2.SIFT_create(nfeatures=15000)
results = {}
for name, f in [("gray", lambda x: cv2.createCLAHE(3.0, (16, 16)).apply(x)), ("grad", grad)]:
    a, b = f(m), f(nm)
    ka, da = sift.detectAndCompute(a, None)
    kb, db = sift.detectAndCompute(b, None)
    bf = cv2.BFMatcher(cv2.NORM_L2)
    mt = bf.knnMatch(da, db, k=2)
    good = [x[0] for x in mt if len(x) == 2 and x[0].distance < 0.8 * x[1].distance]
    if len(good) < 10:
        print(name, "too few matches", len(good)); continue
    pa = np.float32([ka[g.queryIdx].pt for g in good])
    pb = np.float32([kb[g.trainIdx].pt for g in good])
    H, inl = cv2.findHomography(pa, pb, cv2.RANSAC, 3.0)
    n_in = int(inl.sum())
    print(f"{name}: kp {len(ka)}/{len(kb)} good {len(good)} inliers {n_in}")
    results[name] = (n_in, H, pa[inl.ravel() == 1], pb[inl.ravel() == 1])

best = max(results.values(), key=lambda r: r[0])
n_in, H, pa, pb = best
# residuals
proj = cv2.perspectiveTransform(pa.reshape(-1, 1, 2), H).reshape(-1, 2)
res = np.linalg.norm(proj - pb, axis=1)
print("inliers", n_in, "median residual (small px)", np.median(res), "p90", np.percentile(res, 90))
# scale H back to full-res coordinates
S = np.diag([DS, DS, 1.0]); Si = np.diag([1.0 / DS, 1.0 / DS, 1.0])
Hf = S @ H @ Si
np.save(os.path.join(out, "H_global.npy"), Hf)
print("H_full=\n", Hf)
# save inlier points (full res) for local-distortion analysis
np.save(os.path.join(out, "H_inliers.npy"), np.hstack([pa * DS, pb * DS]))

# check image: warp metal onto no-metal (small scale), blend
wm = cv2.warpPerspective(m, H, (nm.shape[1], nm.shape[0]))
chk = np.dstack([nm, wm, nm])  # magenta = nometal, green = metal
cv2.imwrite(os.path.join(out, "global_check.jpg"), chk, [cv2.IMWRITE_JPEG_QUALITY, 85])
