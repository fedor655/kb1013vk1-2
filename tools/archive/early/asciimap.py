"""asciimap.py <work> M|D x0 y0 x1 y1 step: ASCII map of net ids (one char per net, legend printed)"""
import sys, os, collections
import numpy as np
w, L = sys.argv[1], sys.argv[2]; x0, y0, x1, y1, st = map(int, sys.argv[3:8])
g = np.load(os.path.join(w, "gnet" + L + ".npy"), mmap_mode="r")
a = np.asarray(g[y0:y1:st, x0:x1:st])
ids = collections.Counter(a.ravel().tolist()); ids.pop(-1, None)
chars = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789#$%&*+=?@"
cm = {n: chars[i % len(chars)] for i, (n, _) in enumerate(ids.most_common())}
print("     " + "".join(str((x0 + i * st) // 10 % 10) if (x0 + i * st) % 10 == 0 else " " for i in range(a.shape[1])))
for j, row in enumerate(a):
    print(f"{y0 + j * st:5d}" + "".join(cm.get(v, ".") for v in row.tolist()))
print("legend:", " ".join(f"{c}={n}" for n, c in cm.items()))
