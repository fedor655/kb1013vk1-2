"""maps.py workdir sim_netlist.json : the two photos and the "which wire is this pixel" maps for the live page -> data/maps.js, data/photo.js
workdir holds gnetM.npy / gnetD.npy of the same build (net numbers per pixel), gm.npy (metal photo) and full/nm.npy (photo without the metal)."""
import sys, os, json, zlib, base64, collections
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.dirname(os.path.abspath(__file__)); X0, Y0, X1, Y1 = 860, 380, 9540, 7440; F = 3
def ntype(work, w, h):
    """n or p diffusion for every pixel of the small map: the pieces of diffusion are taken one by one, the colour on the photo without metal decides (n+ is yellow-green, p+ blue; what lay under metal is paler)"""
    g = np.load(os.path.join(work, "gpieceD.npy"), mmap_mode="r")[Y0:Y0 + h * F, X0:X0 + w * F]; nm = np.load(os.path.join(work, "full", "nm.npy"), mmap_mode="r")[Y0:Y0 + h * F, X0:X0 + w * F]
    q = np.asarray(g[1::F, 1::F]); c = cv2.cvtColor(np.ascontiguousarray(nm[1::F, 1::F]), cv2.COLOR_BGR2LAB); m = q >= 0; k = int(q.max()) + 1; yes = np.bincount(q[m], (c[..., 2][m] > 121).astype(np.float64), k); al = np.bincount(q[m], None, k); return np.where(m, (yes > .5 * al)[np.clip(q, 0, None)], False)
def main(work, nlp, out=None, open_version=False):
    """open_version: no photographs (they belong to their author), only the maps"""
    nl = json.load(open(nlp)); T = nl["transistors"]; out_dir = out or os.path.join(HERE, "data"); H = open(os.path.join(out_dir, "netlist.js"), encoding="utf-8").read(); head = json.loads(H[H.index("{"):H.index(";\nCHIP.data")]); raw = base64.b64decode(H[H.index('CHIP.data="') + 11:H.rindex('"')]); o, n, _ = head["blocks"]["netid"]; netid = np.frombuffer(raw, np.uint16, n, o); lut = np.full(65536, 0xffff, np.uint16); lut[netid] = np.arange(n)
    w, h = (X1 - X0) // F, (Y1 - Y0) // F; out = {}
    # wires that joined the netlist after the maps were made (night28/edge28.py): pieces of the drawing that belong to them, and the 57 pads
    pads = {p["name"]: p for p in nl.get("pads", [])}; R1S = pads["R1 strong"]["net"] if pads else -1; EXTRA = {8333: R1S, 8453: R1S, 8365: pads["R1"]["net"], 8656: R1S + 1, 10068: next(k for k, v in nl["nets"].items() if v.get("name") == "VSS")} if pads else {}; ALIAS = {3124: 3181} if pads else {}
    def shrink(name):                                         # one pixel out of 3 x 3: the middle one if it is on a wire, else a neighbour
        g = np.load(os.path.join(work, name), mmap_mode="r")[Y0:Y0 + h * F, X0:X0 + w * F]; e = np.load(os.path.join(work, name.replace("gnet", "gcomp")), mmap_mode="r")[Y0:Y0 + h * F, X0:X0 + w * F]; r = None
        for dy, dx in ((1, 1), (0, 1), (2, 1), (1, 0), (1, 2), (0, 0), (2, 2), (0, 2), (2, 0)):
            q = np.asarray(g[dy::F, dx::F]).astype(np.int64); z = np.asarray(e[dy::F, dx::F])
            for k, v in EXTRA.items(): q[(q < 0) & (z == k)] = int(v)
            for k, v in ALIAS.items(): q[q == k] = v
            r = q if r is None else np.where(r < 0, q, r)
        return np.where((r >= 0) & (r < 65535), lut[np.clip(r, 0, 65535)], 0xffff).astype(np.uint16)
    M, D = shrink("gnetM.npy"), shrink("gnetD.npy")
    for p in nl.get("pads", []):                              # the pads themselves: squares of about 200 pixels round the place where the wire was bonded
        x, y = (p["x"] - X0) / F, (p["y"] - Y0) / F; z = M[int(y - 33):int(y + 33), int(x - 33):int(x + 33)]; z[z == 0xffff] = lut[p["net"]]
    # the strips of the ROM array: their nets come from the model of the array, so they are drawn from its cells
    side = collections.defaultdict(list); rom = [t for t in T if t.get("tile") == "ROM"]; ys = [t["y"] for t in rom]; ya, yb = min(ys) - 14, max(ys) + 14
    for t in rom: side[t["s"]].append(t["x"]); side[t["d"]].append(t["x"])
    xs = {k: (min(v) + max(v)) / 2 for k, v in side.items()}; D[int((ya - Y0) / F):int((yb - Y0) / F), int((min(xs.values()) - 14 - X0) / F):int((max(xs.values()) + 14 - X0) / F)] = 0xffff
    for k, x in xs.items():
        if lut[k] != 0xffff and max(side[k]) - min(side[k]) < 60: c = int(round((x - X0) / F)); D[int((ya - Y0) / F):int((yb - Y0) / F), max(0, c - 1):c + 1] = lut[k]
    # the memory cells were built from one template, their wires are not on the maps: every cell becomes a plate that shows its bit
    from types import SimpleNamespace; import export; nm = {int(k): v.get("name") for k, v in nl["nets"].items()}; sm = SimpleNamespace(T=T, VDD={k for k, v in nm.items() if v == "VDD"}, VSS={k for k, v in nm.items() if v == "VSS"}); own = collections.defaultdict(list)
    for t in T:
        if t.get("tile") == "RAM": own[t["g"]].append(t); own[t["s"]].append(t); own[t["d"]].append(t)
    for k, v in export.ram(sm).items():
        for q in v:
            c = own[q]; xa, xb = min(t["x"] for t in c) - 10, max(t["x"] for t in c) + 10; ya, yb = min(t["y"] for t in c) - 12, max(t["y"] for t in c) + 12; r = np.s_[int((ya - Y0) / F):int((yb - Y0) / F), int((xa - X0) / F):int((xb - X0) / F)]; z = D[r]; z[(z == 0xffff) & (M[r] == 0xffff)] = lut[q]
    # the 64 row lines of the program memory (metal, straight across the array); a pixel of silicon carries in its upper bit whether it is n type
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools")); from public import build; G = build.with_program(nl, bytes(0x740))[3]; wl = {int(v["name"][6:]): int(k) for k, v in nl["nets"].items() if (v.get("name") or "").startswith("ROM_WL")}; X = np.arange(int((2440 - X0) / F), int((6765 - X0) / F))
    for r in range(64):
        Y = np.round((G["y"][r] + G["sy"] * (X * F + X0 - 4640) - Y0) / F).astype(int)
        for o in (-2, -1, 0, 1): z = M[Y + o, X]; M[Y + o, X] = np.where(z == 0xffff, lut[wl[r]], z)
    D = np.where((D != 0xffff) & ntype(work, w, h), D | 0x8000, D).astype(np.uint16)
    enc = lambda a: base64.b64encode(zlib.compress(a.astype("<u2").tobytes(), 9)).decode()
    with open(os.path.join(out_dir, "maps.js"), "w", encoding="utf-8", newline="\n") as f: f.write("window.MAPS=" + json.dumps(dict(w=w, h=h, f=F, x0=X0, y0=Y0, metal=enc(M), diff=enc(D)), separators=(",", ":")) + ";\n")
    if open_version: print("map", w, "x", h, "pixels on wires: metal", round(float((M != 0xffff).mean()), 3), "silicon", round(float((D != 0xffff).mean()), 3), "of it n type", round(float(((D != 0xffff) & (D >= 0x8000)).sum() / max(1, (D != 0xffff).sum())), 3), os.path.getsize(os.path.join(out_dir, "maps.js")) // 1024, "KB"); return
    ph = {}
    for k, p in (("metal", "gm.npy"), ("silicon", "full/nm.npy")):
        a = np.asarray(np.load(os.path.join(work, p), mmap_mode="r")[Y0:Y0 + h * F, X0:X0 + w * F]); a = cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA); ok, b = cv2.imencode(".jpg", a, [cv2.IMWRITE_JPEG_QUALITY, 74]); ph[k] = "data:image/jpeg;base64," + base64.b64encode(b.tobytes()).decode()
    with open(os.path.join(out_dir, "photo.js"), "w", encoding="utf-8", newline="\n") as f: f.write("window.PHOTO=" + json.dumps(ph) + ";\n")
    print("map", w, "x", h, "pixels on wires: metal", round(float((M != 0xffff).mean()), 3), "silicon", round(float((D != 0xffff).mean()), 3), {f: os.path.getsize(os.path.join(HERE, "data", f)) // 1024 for f in os.listdir(os.path.join(HERE, "data"))}, "KB")
    np.savez_compressed(os.path.join(work, "live_maps.npz"), M=M, D=D)
if __name__ == "__main__": main(sys.argv[1], sys.argv[2])
