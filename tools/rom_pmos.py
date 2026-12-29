"""ROM as it lies in the silicon (overrides key "rom": {"model": "pmos"}); replaces the devices of romtpl.py in the finished netlist.

The array is NOT a set of series chains.  Vertical p+ strips (pitch 17.5 px) are the bit lines; a cell is a p-channel transistor
BETWEEN two neighbouring strips (thin-oxide window 8 x 3 px under the word line, current across the field gap).  Word lines are
active low (the row decoder pulls every line but the selected one up).  One bit group (group g = data bit g):

    left half   columns 0..15, strips s0..s16      s0 = source line (shared with the right half of the group g - 1)
    right half  columns 17..29, strips t17..t30    t30 = source line (= s0 of the group g + 1);  column 16 is the gap, no cells

The windows over the array SHORT columns: with its select line low a window joins the two strips at the ends of its span, so only the
column whose select lines are all high stays between the source line and the sense strip (s16 / t17).  L5c / L5t join the sense strip
of the left / right half to the root.  ROM_EVAL low: source lines on VDD (p keys below the array); high: sense strips on VSS (n keys).
A present cell therefore pulls the root up in the read phase: data = 1 where the window is, no inversion.
Page number = L4t..L1t; half = NOT L5t (L5t = 1: pages 0-15 on the left).  Row 63 (step 3F, never addressed) holds 80."""
import json, os
import numpy as np
LEFT = [("L4c", 0, 8), ("L4t", 8, 16), ("L3c", 0, 4), ("L3t", 4, 8), ("L3t", 8, 12), ("L3c", 12, 16), ("L2c", 0, 2), ("L2t", 2, 4), ("L2t", 4, 6), ("L2c", 6, 8),
        ("L2c", 8, 10), ("L2t", 10, 12), ("L2t", 12, 14), ("L2c", 14, 16)] + [(("L1t" if j % 4 in (0, 3) else "L1c"), j, j + 1) for j in range(16)]
RIGHT = [("L4t", 17, 22), ("L4c", 22, 30), ("L3c", 17, 21), ("L3t", 21, 22), ("L3t", 22, 26), ("L3c", 26, 30), ("L2c", 17, 19), ("L2t", 19, 21), ("L2c", 22, 24),
         ("L2t", 24, 26), ("L2t", 26, 28), ("L2c", 28, 30)] + [(("L1t" if j in (17, 20, 22, 25, 26, 29) else "L1c"), j, j + 1) for j in range(17, 30) if j != 21]
Y = dict(L5c=4757, L5t=4777, L4t=4799, L4c=4818, L3t=4841, L3c=4860, L2t=4890, L2c=4913, L1t=4957, L1c=4997)      # window rows at the left edge (the array is tilted by 4.2 px / 1000)
WIN = dict(L5c=(267, 8), L5t=(211, 8), L2t=(395 // 7, 7), L2c=(32, 7), L1t=(21, 8), L1c=(21, 8))                    # width x length of the channel
def apply(nl, base, rom):
    T = nl["transistors"]; nets = nl["nets"]; ids = {}
    for k, v in nets.items():
        if v.get("name"): ids.setdefault(v["name"], int(k))
    VDD = 95 if nets.get("95", {}).get("name") == "VDD" else ids["VDD"]; VSS = ids["VSS"]; gr = json.load(open(os.path.join(base, rom["grid"]))); bits = np.load(os.path.join(base, rom["bits"]) if not os.path.isabs(rom["bits"]) else rom["bits"]); cross = gr["crossings"]; R, C = bits.shape
    top = max(int(k) for k in nets) + 1; new = {}
    def net(key):
        nonlocal top
        if key not in new: new[key] = top; nets[str(top)] = {"name": None, "port": False}; top += 1
        return new[key]
    S = lambda g, j: net(("SRC", g)) if j == 0 else net(("SRC", g + 1)) if j == 30 else net((g, j))
    X = lambda j, y: 2535.0 + 17.531 * j + (y - 5030) * -.0035
    # word line 63: extracted in two pieces, its crossings read as devices
    wl63 = sorted({t["g"] for t in T if t["type"] == "p" and t["tile"] not in ("ROM", "ROMT") and 2520 < t["x"] < 6740 and 6455 < t["y"] - (t["x"] - 2535) * .0042 < 6470 and not nets.get(str(t["g"]), {}).get("name")})
    keep = []; stat = dict(cells=0, tree=0, bottom=0, false=0)
    for t in T:
        if t["tile"] == "ROM" or (t["tile"] == "ROMT" and t["x"] > 2480): continue
        if t["g"] in wl63 and 2520 < t["x"] < 6740: stat["false"] += 1; continue
        keep.append(t)
    if wl63:
        a = wl63[0]
        for t in keep:
            for q in "gsd":
                if t[q] in wl63: t[q] = a
        nets[str(a)] = {"name": "ROM_WL63", "port": False}; ids["ROM_WL63"] = a
    nid = max(t["id"] for t in keep) + 1
    def add(x, y, g, s, d, w, l, tile, ty="p", o="v", win=None):
        nonlocal nid
        keep.append(dict(id=nid, x=round(x, 1), y=round(y, 1), type=ty, orient=o, g=g, s=s, d=d, tile=tile, win=win or ([w, l, w * l] if o == "v" else [l, w, w * l]))); nid += 1
    for g in range(8):
        for r in range(R + 1):
            wl = ids.get(f"ROM_WL{r}")
            if wl is None: continue
            for j in range(30):
                b = (g == 7 and j != 16) if r == R else bits[r, 30 * g + j]
                if not b: continue
                x, y = cross[r][30 * g + j] if r < R else (cross[R - 1][30 * g + j][0], cross[R - 1][30 * g + j][1] + 23)
                add(x, y, wl, S(g, j), S(g, j + 1), 3, 8, "ROM", o="h"); stat["cells"] += 1
        for half, sense, first in ((LEFT, 16, 0), (RIGHT, 17, 17)):
            for l, a, b in half:
                y = Y[l] + (X(30 * g + a, 4900) - 2535) * .0042; w, n = WIN.get(l, (17 * (b - a) - 18, 8)); x = X(30 * g + (a + b - 1) / 2, y); add(x, y, ids["ROM_" + l], S(g, a), S(g, b), max(10, w), n, "ROMT", o="h" if l in ("L1t", "L1c") else "v"); stat["tree"] += 1
            l = "L5c" if first == 0 else "L5t"; w, n = WIN[l]; x = X(30 * g + (7.5 if first == 0 else 22.8), 4757); add(x, Y[l] + (x - 2535) * .0042, ids["ROM_" + l], ids[f"ROM_ROOT{g}"], S(g, sense), w, n, "ROMT"); stat["tree"] += 1
            x = X(30 * g + (9.5 if first == 0 else 21.4), 6529); add(x, 6529 + (x - 2535) * .0042, ids["ROM_EVAL"], S(g, sense), VSS, 50, 8, "ROMT", "n"); stat["bottom"] += 1
    for g in range(9):
        x = X(30 * g, 6529) + (12 if g == 0 else -36 if g == 8 else 14); add(x, 6529 + (x - 2535) * .0042, ids["ROM_EVAL"], net(("SRC", g)), VDD, 127 if g == 0 else 80 if g == 8 else 201, 8, "ROMT"); stat["bottom"] += 1
    nl["transistors"] = keep
    for k in [k for k, v in nets.items() if (v.get("name") or "").startswith("ROM_BOT")]: del nets[k]
    nl["rom_nets"] = {str(v): "/".join(map(str, k)) for k, v in new.items()}; print("ROM as p-channel array:", stat); return nl
if __name__ == "__main__":
    import sys
    B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); nl = json.load(open(sys.argv[1])); apply(nl, B, {"grid": "chip/rom/rom_grid.json", "bits": "chip/rom/rom_bits.npy"}); json.dump(nl, open(sys.argv[2], "w"), indent=0)
