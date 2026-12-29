"""halo.py : colour and thickness of the pieces that lie in the field; true strips (saturated) versus halos (grey-green)"""
import sys, json, numpy as np, cv2, collections
sys.path.insert(0, r"D:/kb1013vk1-2/tools")
import egraph
F = json.load(open("../out/fieldpieces.json")); art = {(q["tile"], q["id"]) for q in json.load(open("../out/fieldart.json"))}
nm = np.load("full/nm.npy", mmap_mode="r"); tiles = {t["id"]: t for t in json.load(open("tiles/tiles.json"))["tiles"]}
cache = {}; out = []
for o in F:
    tid, p = o[8], o[9]; t = tiles[tid]
    if tid not in cache: cache.clear(); cache[tid] = egraph.load_sub(".", tid)["sreg"]
    b = o[4]; P = cache[tid][b[1] - t["oy"]:b[3] + 1 - t["oy"], b[0] - t["ox"]:b[2] + 1 - t["ox"]] == p
    q = cv2.cvtColor(np.ascontiguousarray(nm[b[1]:b[3] + 1, b[0]:b[2] + 1]), cv2.COLOR_BGR2LAB)[P]
    dt = cv2.distanceTransform(np.pad(P, 1).astype(np.uint8), cv2.DIST_L2, 3)
    L, A, B = np.median(q, 0); out.append(dict(tile=tid, id=p, box=b, x=o[5][0], y=o[5][1], net=o[6], name=o[7], con=o[0], links=o[1], term=o[2], area=o[3], L=float(L), A=float(A), B=float(B), Lsd=float(q[:, 0].std()), th=float(dt.max() * 2), art=(tid, p) in art))
json.dump(out, open("../out/halo.json", "w"))
print("L hist", np.histogram([q["L"] for q in out], bins=range(60, 220, 10)))
print("A hist", np.histogram([q["A"] for q in out], bins=range(96, 144, 4)))
for q in sorted([q for q in out if q["art"] and q["name"] is None or q["art"] and q["con"] > 1], key=lambda q: q["L"]): print(q["tile"], q["id"], q["box"], q["net"], q["name"], "con", q["con"], "area", q["area"], "Lab", q["L"], q["A"], q["B"], "sd", round(q["Lsd"]), "th", round(q["th"], 1))
