"""export.py netlist.json : the transistor netlist packed for the browser -> data/netlist.js (base64 of one binary block + a JSON header)

Everything the simulator needs: transistors (type, gate, two sides, conductance), capacitance and switching time of every net, the ROM cells as
bit masks, which nets are supplies, oscillator, buttons, segment pads.  Positions of the transistors go along for the map."""
import sys, os, json, base64, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, os.path.join(ROOT, "tools"))
from simlib import Sim
def main(path, out=None, extra=None):
    """out: another file for the result; extra (the open version): registers of the processor, the pads of the test mode, which pair of strips is which bit of the program"""
    s = Sim(path); c = s.c; net = [int(n) for n in c.net]; ix = c.idx; T = c.T; full = json.load(open(path))["transistors"]; vdd, vss = set(c.vdd), set(c.gnd); rail = vdd | vss
    wl = {v: k for k, v in s.nm.items() if v.startswith("ROM_WL")}; wn = {n: int(v[6:]) for v, n in wl.items()}
    rom = [t for t in T if t.get("tile") == "ROM" and t["type"] == "p" and t["g"] in wn and t["s"] != t["d"] and not {t["s"], t["d"]} & rail]; rid = {t["id"] for t in rom}; dev = [t for t in T if t["id"] not in rid] + rom
    nd = len(dev) - len(rom); blk, head = [], {}
    def put(name, a):
        a = np.asarray(a); off = sum(len(b) for b in blk); pad = -off % 8; blk.append(b"\0" * pad); head[name] = [off + pad, len(a), a.dtype.name]; blk.append(a.tobytes())
    put("type", np.array([t["type"] == "n" for t in dev], np.uint8)); put("gate", np.array([ix[t["g"]] for t in dev], np.uint16)); put("a", np.array([ix[t["s"]] for t in dev], np.uint16)); put("b", np.array([ix[t["d"]] for t in dev], np.uint16))
    put("cond", np.array([s.cond[t["id"]] for t in dev[:nd]], np.float32)); put("cap", np.array([s.cap.get(n, 1) for n in net], np.float32)); put("delay", np.array([s.DL.get(n, 5) for n in net], np.uint16))
    put("x", np.array([round(t["x"]) for t in dev], np.uint16)); put("y", np.array([round(t["y"]) for t in dev], np.uint16)); box = lambda t, i: 36 if t.get("tile") == "edge" and max(t["win"][:2]) > 36 else min(255, max(4, round((t.get("win") or [6, 6])[i])))          # a meander gate is shown as a square in its middle
    put("w", np.array([box(t, 0) for t in dev], np.uint8)); put("h", np.array([box(t, 1) for t in dev], np.uint8))
    M = {}
    for t in rom: k = tuple(sorted((ix[t["s"]], ix[t["d"]]))); M[k] = M.get(k, 0) | 1 << wn[t["g"]]
    if extra:                                                # every pair of strips, also those where this program has no cell: the page can put another program in
        for a, b, g, p in extra["pairs"]: M.setdefault(tuple(sorted((ix[a], ix[b]))), 0)
    K = sorted(M); put("ra", np.array([k[0] for k in K], np.uint16)); put("rb", np.array([k[1] for k in K], np.uint16)); put("rm", np.array([M[k] >> 32 * j & 0xffffffff for k in K for j in (0, 1)], np.uint32)); put("wl", np.array([ix.get(wl.get(f"ROM_WL{i}"), -1) for i in range(64)], np.int32))
    d = s.dev; com = lambda p, n: ({p["s"], p["d"]} & {n["s"], n["d"]}).pop(); W = json.load(open(os.path.join(HERE, "pads.json")))
    pad = {k: com(d(*map(float, p.split(",")), "p"), d(*n, "n")) for k, (p, n) in W["segments"].items()}; seg = [pad[f"{o}.{b}"] for o in range(9) for b in range(4)]
    at = lambda v: d(v[1], v[2], v[0])[v[3]]
    io = [s.K, s.ACL, com(d(5326.5, 6727, "p"), d(5341, 6848, "n")), com(d(4948.5, 6703, "p"), d(4948, 6820, "n"))] + [d(*p)["g"] for p in ((9031.5, 3005.5), (9020.5, 2937), (8986.5, 2793), (8986.5, 2678.5))] + [d(*p)["g"] for p in ((6468, 7051), (6789, 6874.5), (7320, 7038), (7625, 6942))] + [d(9229.5, 6584.5, "n")["g"], s.S, s.R] + seg
    put("io", np.array([ix[n] for n in io], np.uint32)); put("vdd", np.array([ix[n] for n in vdd if n in ix], np.uint32)); put("vss", np.array([ix[n] for n in vss if n in ix], np.uint32)); put("netid", np.array(net, np.uint16))
    ac = [d(x, y, "n", 1)["d"] for x, y in ((5105, 3278.5), (5733, 3281.5), (6105.5, 3282.5), (6643.5, 3284.5))]
    reg = dict(pl=[ix[o] for o, x in s.PL], pg=[ix[o] for o, x in s.PG], ir=[ix[r["X"]] for r in s.IR], acc=[ix[n] for n in ac], wp=[ix[at(W["wprime"][f"{o}.{b}"])] for o in range(9) for b in range(4)], w=[ix[at(W["w"][f"{o}.{b}"])] for o in range(9) for b in range(4)])
    # for the live check against the model of the processor: the four upper stages of the divider, the flag of the second (0 = a second is over), skip flag, carry, end of the reset
    reg.update(dv=[ix[d(*p, "p")["g"]] for p in ((8363, 4269), (8385, 4133), (8408, 4178), (8430, 4315))], gm=ix[d(8462, 4906.5, "p")["g"]], skp=ix[d(7952, 1218, "p")["g"]], cry=ix[d(8028, 3666, "p")["g"]], rst=ix[d(8043, 1320.5)["g"]])
    from collections import defaultdict
    sys.path.insert(0, os.path.join(ROOT, "tools")); cells = ram(s); reg["ram"] = [[ix[n] for n in cells[k]] for k in sorted(cells)]; reg["ramkey"] = sorted(cells)
    if extra:
        reg["sys"] = {k: [ix[n] if n > 0 else -ix[-n] for n in v] for k, v in extra["SYS"].items()}; reg["pad"] = {k: ix[n] for k, n in s.pads.items()}; assert all(q for v in reg["sys"].values() for q in v)
        bus = {ix[ir]: ix[p] for p, ir in extra["TESTBUS"].items()}; reg["testbus"] = [bus[n] for n in reg["ir"]]; bit = {(a, b): (g, p) for a, b, g, p in extra["pairs"]}; put("rombit", np.array([p << 3 | g for g, p in (bit[tuple(sorted((net[a], net[b])))] for a, b in K)], np.uint16))
        G = extra["grid"]; put("romx", np.array([G["x"][tuple(sorted((net[a], net[b])))] for a, b in K], np.float32)); put("romy", np.array(G["y"], np.float32)); reg["slope"] = [round(G["sx"], 6), round(G["sy"], 6)]          # where a cell of the program memory stands: column, row, turn of the photo
    raw = b"".join(blk); head = dict(n=len(net), nt=len(dev), nd=nd, np=len(K), romc=s.cond[rom[0]["id"]], blocks=head, reg=reg, build=extra["build"] if extra else os.path.basename(path)); out = out or os.path.join(HERE, "data", "netlist.js")
    with open(out, "w", encoding="utf-8", newline="\n") as f: f.write("window.CHIP=" + json.dumps(head, separators=(",", ":")) + ";\nCHIP.data=\"" + base64.b64encode(raw).decode() + "\";\n")
    print("nets", len(net), "transistors", len(dev), "of them ROM cells", len(rom), "strip pairs", len(K), "bytes", len(raw), "file", os.path.getsize(out)); return head, s
def ram(s):
    T = [t for t in s.T if t.get("tile") == "RAM"]; inv = collections.defaultdict(dict); ch = collections.defaultdict(list)
    for t in T:
        r = s.VDD if t["type"] == "p" else s.VSS
        if t["s"] in r or t["d"] in r: inv[(t["g"], t["d"] if t["s"] in r else t["s"])][t["type"]] = t
        ch[t["s"]].append((t, t["d"])); ch[t["d"]].append((t, t["s"]))
    C = []
    for (q, nq), d in inv.items():
        if len(d) != 2: continue
        fb = [t for t, o in ch[q] if t["g"] == nq]; tg = [(t, o) for t, o in ch[q] if t["g"] != nq]
        if len(fb) == 2 and tg: C.append((q, next(t["g"] for t, o in tg if t["type"] == "p"), tg[0][1], fb[0]["x"], fb[0]["y"]))
    o = lambda k, p: sorted({z[k] for z in C}, key=lambda w: np.mean([z[p] for z in C if z[k] == w])); R = {w: 12 - i for i, w in enumerate(o(1, 4))}; B = {b: i for i, b in enumerate(o(2, 3))}; Q = {(R[z[1]], B[z[2]]): z[0] for z in C}; assert len(Q) == 260
    K = lambda b, m: (m, 9 - m, 10 + m, 19 - m)[b]; return {(m << 4) | l: [Q[(l, K(b, m))] for b in range(4)] for m in range(5) for l in range(13)}
if __name__ == "__main__": main(sys.argv[1])
