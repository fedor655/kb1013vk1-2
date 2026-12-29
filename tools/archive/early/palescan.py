"""palescan.py <work> <overrides.json> <out.json> [gallery.png] : dry run of chan.tile_channels (with the pale p
criterion) over all tiles on the current sub.npz (already cut by the last build, so only new channels show);
nothing is saved. Lists the new transistors in each tile's core with the global nets (ram maps) of gate / sides."""
import sys, os, json
import numpy as np, cv2
T_ = r"D:/kb1013vk1-2/tools"
sys.path.insert(0, T_)
import egraph, chan, romtpl
work, ovp, outp = sys.argv[1], sys.argv[2], sys.argv[3]
gal = sys.argv[4] if len(sys.argv) > 4 else None
G_ = json.load(open(ovp, encoding="utf-8"))
rf = romtpl.RomFrame(os.path.dirname(T_), G_["rom"]) if G_.get("rom") else None
skip = egraph.array_skip(G_, rf)
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
gM = np.load(os.path.join(work, "gnetM.npy"), mmap_mode="r"); gD = np.load(os.path.join(work, "gnetD.npy"), mmap_mode="r")
out = []
for t in tiles:
    z = np.load(os.path.join(work, "tiles", t["id"], "sub.npz"))
    tr, sreg, oreg, nst = chan.tile_channels(work, t, z["sreg"].copy(), z["oreg"], z["smreg"], bright_skip=skip)
    c = t["core"]
    for r in tr:
        X, Y = r["x"] + t["ox"], r["y"] + t["oy"]
        if not (c[0] <= X < c[2] and c[1] <= Y < c[3]): continue
        Xi, Yi = int(round(X)), int(round(Y))
        g = int(gM[Yi, Xi])
        # side nets: look 8 px off the stripe along its normal in the old diffusion map
        dx, dy = (8, 0) if r["orient"] == "h" else (0, 8)
        sa, sb = int(gD[Yi - dy, Xi - dx]), int(gD[Yi + dy, Xi + dx])
        out.append(dict(x=round(X, 1), y=round(Y, 1), type=r["type"], orient=r["orient"], ln=round(r["ln"]), th=round(r["th"]),
                        tile=t["id"], g_net=g, side_nets=[sa, sb]))
    del z, sreg, oreg
    print(t["id"], "new", sum(1 for o in out if o["tile"] == t["id"]), flush=True)
json.dump(out, open(outp, "w"), indent=0)
print("total new channels:", len(out), " n", sum(o["type"] == "n" for o in out), " p", sum(o["type"] == "p" for o in out))
rails = {0: "VDD", 1: "VSS", 728: "GND"}
print("gate on a rail:", [(o["x"], o["y"], rails[o["g_net"]]) for o in out if o["g_net"] in rails])
if gal and out:
    nm = np.load(os.path.join(work, "full", "nm.npy"), mmap_mode="r"); gm = np.load(os.path.join(work, "gm.npy"), mmap_mode="r")
    tl = []
    for o in out[:96]:
        X, Y = int(o["x"]), int(o["y"]); R = 24
        a = cv2.resize(np.ascontiguousarray(nm[Y - R:Y + R, X - R:X + R]), None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
        b = cv2.resize(np.ascontiguousarray(gm[Y - R:Y + R, X - R:X + R]), None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
        im = np.hstack([a, b]); cv2.circle(im, (72, 72), 6, (0, 0, 255), 1)
        cv2.putText(im, f"{X},{Y} {o['type']} L{o['ln']}", (2, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (0, 255, 255), 1)
        cv2.putText(im, f"g{o['g_net']}", (2, 140), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (0, 255, 255), 1)
        tl.append(im)
    while len(tl) % 6: tl.append(np.zeros_like(tl[0]))
    cv2.imwrite(gal, np.vstack([np.hstack(tl[i:i + 6]) for i in range(0, len(tl), 6)]))
    print("gallery", gal)
