"""gmaps.py <work> : global (no-metal frame) mosaics from the tile cores:
  gm.npy      warped metal photo (uint8 HxWx3)
  gnetM.npy   net id of the extracted metal under each pixel (int32, -1 = none)
  gnetD.npy   net id of the extracted diffusion/poly piece under each pixel (int32, -1 = none)
  gcompM.npy, gcompD.npy   egraph component index (also for pieces that are in no net)
Nets are the chip_netlist ids (egraph_gid)."""
import sys, os, json, pickle
import numpy as np, cv2
work = sys.argv[1]
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
D = pickle.load(open(os.path.join(work, "egraph.pkl"), "rb"))
comp = np.load(os.path.join(work, "egraph_comp.npy"))
gid = {int(k): v for k, v in json.load(open(os.path.join(work, "egraph_gid.json"))).items()}
pmap = {}; cmap = {}
for i, k in enumerate(D["key"]):
    if isinstance(k, tuple) and len(k) == 3 and k[1] in ("M", "D") and isinstance(k[0], str):
        cmap.setdefault(k[0], {})[(k[1], int(k[2]))] = int(comp[i])
        n = gid.get(int(comp[i]))
        if n is not None: pmap.setdefault(k[0], {})[(k[1], int(k[2]))] = n
H = max(t["core"][3] for t in tiles); W = max(t["core"][2] for t in tiles)
want = sys.argv[2].split(",") if len(sys.argv) > 2 else ["gm", "gnetM", "gnetD", "gcompM", "gcompD"]
del D, comp
for name in want:
    if name == "gm":
        out = np.zeros((H, W, 3), np.uint8)
    else:
        out = np.full((H, W), -1, np.int32)
        mp_all = pmap if name.startswith("gnet") else cmap
        L = name[-1]
    for t in tiles:
        c = t["core"]; ox, oy = t["ox"], t["oy"]
        x0, x1, y0, y1 = c[0] - ox, c[2] - ox, c[1] - oy, c[3] - oy
        d = os.path.join(work, "tiles", t["id"])
        if name == "gm":
            out[c[1]:c[3], c[0]:c[2]] = cv2.imread(os.path.join(d, "m.png"))[y0:y1, x0:x1]
            continue
        arr = np.load(os.path.join(d, "sub.npz"))["smreg" if L == "M" else "sreg"]
        lut = np.full(int(arr.max()) + 1, -1, np.int32)
        for (L_, lab), n in mp_all.get(t["id"], {}).items():
            if L_ == L and lab < len(lut): lut[lab] = n
        out[c[1]:c[3], c[0]:c[2]] = lut[arr[y0:y1, x0:x1]]
    np.save(os.path.join(work, name + ".npy"), out)
    print("saved", name, out.shape, int((out >= 0).sum()) if out.ndim == 2 else "")
    del out
