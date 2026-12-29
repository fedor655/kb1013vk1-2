"""twcmp.py <dirA> <dirB> <tile...> [--gal out.png] : transistors of two extractions of the same tiles.
Prints counts, the new / lost transistors (by rounded centre), and optionally a gallery of the new
ones (nm with source red / drain green | metal, 4x)."""
import sys, os, json
import numpy as np, cv2
args = sys.argv[1:]
gal = None
if "--gal" in args:
    k = args.index("--gal"); gal = args[k + 1]; del args[k:k + 2]
da, db, tiles = args[0], args[1], args[2:]
cells = []
for t in tiles:
    a = json.load(open(os.path.join(da, t, "netlist.json"))); b = json.load(open(os.path.join(db, t, "netlist.json")))
    key = lambda x: (round(x["x"]), round(x["y"]))
    ta = {key(x) for x in a["transistors"]}; tb = {key(x) for x in b["transistors"]}
    new = [x for x in b["transistors"] if key(x) not in ta]
    lost = [x for x in a["transistors"] if key(x) not in tb]
    info = [p for p in b["problems"] if "tiny" in p]
    print(t, len(a["transistors"]), "->", len(b["transistors"]), "new", len(new), "lost", len(lost),
          "failed", len(a["failed_gates"]), "->", len(b["failed_gates"]), info)
    for x in new: print("   new ", x["x"], x["y"], x["type"], x["orient"], x["el"])
    for x in lost: print("   LOST", x["x"], x["y"], x["type"], x["orient"], x["el"])
    if not gal or not new: continue
    nm = cv2.imread(os.path.join(db, t, "nm.png")); m = cv2.imread(os.path.join(db, t, "m.png"))
    reg = np.load(os.path.join(db, t, "labels.npz"))["reg"]
    for x in new:
        cx, cy = int(round(x["x"])), int(round(x["y"])); R = 20
        if cx < R or cy < R or cx + R > nm.shape[1] or cy + R > nm.shape[0]: continue
        A = nm[cy - R:cy + R, cx - R:cx + R].copy(); Bm = m[cy - R:cy + R, cx - R:cx + R].copy()
        ov = A.copy(); rr = reg[cy - R:cy + R, cx - R:cx + R]; e = x["el"]
        if e[1] and e[1][0] == "D": ov[rr == e[1][1]] = (0, 0, 255)
        if e[2] and e[2][0] == "D": ov[rr == e[2][1]] = (0, 255, 0)
        A = cv2.addWeighted(A, 0.6, ov, 0.4, 0)
        im = np.hstack([cv2.resize(A, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC),
                        cv2.resize(Bm, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)])
        cv2.drawMarker(im, (R * 4, R * 4), (255, 255, 255), cv2.MARKER_TILTED_CROSS, 10, 1)
        cv2.putText(im, f"{t} ({cx},{cy}) {x['type']} {x['orient']}", (3, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)
        cells.append(im)
if gal and cells:
    rows = [np.hstack(cells[i:i + 2]) if len(cells[i:i + 2]) == 2 else np.hstack([cells[i], np.zeros_like(cells[i])])
            for i in range(0, len(cells), 2)]
    for k in range(0, len(rows), 7):
        cv2.imwrite(gal.replace(".png", f"_{k // 7}.png"), np.vstack(rows[k:k + 7]))
    print("gallery", len(cells))
