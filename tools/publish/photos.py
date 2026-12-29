"""photos.py data_folder work_folder repo_folder : the two die photographs by Lisin YT for the open version
  photos/metal.jpg, photos/silicon.jpg    the whole panoramas at a quarter of the size, for reading the texts
  web/data/photo.js                       both layers at the size of the wire map (one map pixel = 3 x 3 photo pixels), loaded by the page when it is asked for
  web/photo/m, web/photo/s                both layers at full size in tiles of 1024 pixels, column_row.jpg; the metal is aligned to the photo without metal
data_folder holds metal10x.jpg and nometal10x.jpg, work_folder gm.npy (aligned metal photo) and full/nm.npy."""
import sys, os, json, base64
import numpy as np, cv2
X0, Y0, X1, Y1, F, S = 860, 380, 9540, 7440, 3, 1024                  # the same window as in maps.py
def main(data, work, repo):
    q = lambda n: [cv2.IMWRITE_JPEG_QUALITY, n, cv2.IMWRITE_JPEG_OPTIMIZE, 1, cv2.IMWRITE_JPEG_PROGRESSIVE, 1]; total = 0
    L = {"m": np.load(os.path.join(work, "gm.npy"), mmap_mode="r"), "s": np.load(os.path.join(work, "full", "nm.npy"), mmap_mode="r")}; w, h = (X1 - X0) // F, (Y1 - Y0) // F; small = {}
    for k, a in L.items():
        out = os.path.join(repo, "web", "photo", k); os.makedirs(out, exist_ok=True); n = 0; low = np.zeros((h, w, 3), np.uint8)
        for j, y in enumerate(range(Y0, Y0 + h * F, S)):
            for i, x in enumerate(range(X0, X0 + w * F, S)):
                t = np.ascontiguousarray(a[y:min(y + S, Y0 + h * F), x:min(x + S, X0 + w * F)]); p = os.path.join(out, f"{i}_{j}.jpg"); ok, b = cv2.imencode(".jpg", t, q(80)); open(p, "wb").write(b.tobytes()); n += len(b)
        for y in range(0, h, 200): t = np.ascontiguousarray(a[Y0 + y * F:Y0 + min(y + 200, h) * F, X0:X0 + w * F]); low[y:y + 200] = cv2.resize(t, (w, t.shape[0] // F), interpolation=cv2.INTER_AREA)
        ok, b = cv2.imencode(".jpg", low, q(72)); small["metal" if k == "m" else "silicon"] = "data:image/jpeg;base64," + base64.b64encode(b.tobytes()).decode(); total += n; print("layer", k, "tiles", (i + 1) * (j + 1), n // 1024, "KB, small", len(b) // 1024, "KB")
    os.makedirs(os.path.join(repo, "web", "data"), exist_ok=True); p = os.path.join(repo, "web", "data", "photo.js"); open(p, "w", encoding="utf-8", newline="\n").write("window.PHOTO=" + json.dumps(small) + ";\n"); print("photo.js", os.path.getsize(p) // 1024, "KB")
    os.makedirs(os.path.join(repo, "photos"), exist_ok=True)
    for src, dst in (("metal10x.jpg", "metal.jpg"), ("nometal10x.jpg", "silicon.jpg")):
        a = cv2.imdecode(np.fromfile(os.path.join(data, src), np.uint8), cv2.IMREAD_REDUCED_COLOR_4); ok, b = cv2.imencode(".jpg", a, q(84)); open(os.path.join(repo, "photos", dst), "wb").write(b.tobytes()); print(dst, a.shape[1], "x", a.shape[0], len(b) // 1024, "KB")
if __name__ == "__main__": main(*sys.argv[1:4])
