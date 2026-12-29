"""gpiece.py : mosaics of the raw pieces (tile cores): gpieceM.npy / gpieceD.npy = tile index * 100000 + piece id (0 = none); D only real diffusion labels"""
import json, numpy as np, sys
sys.path.insert(0, "D:/kb1013vk1-2/tools"); import egraph
tiles = json.load(open("tiles/tiles.json"))["tiles"]; H = max(t["core"][3] for t in tiles); W = max(t["core"][2] for t in tiles)
for L in ("M", "D"):
    out = np.zeros((H, W), np.int32)
    for i, t in enumerate(tiles):
        z = egraph.load_sub(".", t["id"]); a = z["smreg" if L == "M" else "sreg"]; c = t["core"]; q = a[c[1] - t["oy"]:c[3] - t["oy"], c[0] - t["ox"]:c[2] - t["ox"]]
        if L == "D": q = np.where(z["dsub"][q] >= 0, q, 0)
        o = np.where(q > 0, q + i * 100000, 0); out[c[1]:c[1] + q.shape[0], c[0]:c[0] + q.shape[1]] = o
    np.save(f"gpiece{L}.npy", out); print(L, len(np.unique(out)))
