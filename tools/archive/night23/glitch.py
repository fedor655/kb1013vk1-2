"""glitch.py : the moment a cell is lost, time unit by time unit: word lines, bit lines, the cell"""
import sys; sys.path.insert(0, "../t"); from lock import *
at, addr, bitn = int(sys.argv[2]), int(sys.argv[3], 16), int(sys.argv[4]); K = player(101, 200000); c = Lock(sys.argv[1]); c.scr = 40; c.rnd = random.Random(101 * 7919); c.begin()
for i in range(at): e = c.one(K.get(i)); assert not e, e
s = c.s; g = s.get; T = s.T; Q = c.CELL[addr][bitn]; nQ = c.NOT[Q] if hasattr(c, "NOT") else None; rail = s.VDD | s.VSS
def keys(n): return [t for t in T if t.get("tile") == "RAM" and n in (t["s"], t["d"]) and not {t["s"], t["d"]} & rail]
side = {}
for n, nme in ((Q, "Q"), (nQ, "nQ")):
    for t in keys(n): o = t["d"] if t["s"] == n else t["s"]; print(nme, t["type"], "key gate", t["g"], "other side", o, (round(t["x"]), round(t["y"])))
WL = {}
for (d, b) in ((l, 0) for l in range(13)):
    q = c.CELL[(addr & 0x70) | d][bitn]
    for t in keys(q): WL.setdefault(d, set()).add((t["g"], t["type"]))
print("word lines", {f"{k:X}": sorted(v) for k, v in WL.items()}); W = {f"{t}{d:X}": n for d, v in WL.items() for n, t in v if n not in (Q, nQ)}
print("before: B", c.r.bm, f"{c.r.bl:X}", "last", c.last, "IR", f"{s.ir():02X}", "cell", g(Q), g(nQ))
bl = {}
for n, nme in ((Q, "b"), (nQ, "nb")):
    for t in keys(n):
        o = t["d"] if t["s"] == n else t["s"]
        if t["g"] not in (Q, nQ): bl[f"{nme}{o}"] = o
watch = dict(W, **bl, Q=Q, nQ=nQ, S=s.S, R=s.R, B=s.B); print("bit lines", bl)
for cy in range(int(sys.argv[5])):
    for q in range(4):
        old = {k: g(n) for k, n in watch.items()}; s.c.drive(s.K, 1 - s.q % 2); L = []; import ctypes
        for u in range(6000):
            r = swsim3._lib.sim_settle(1); new = {k: g(n) for k, n in watch.items()}; d = [f"{k}={new[k]}" for k in new if new[k] != old[k]]; old = new
            if d: L.append(f"{u}:" + ",".join(d))
            if r == 0: break
        s.q = (s.q + 1) % 4; s.n += s.q == 0; print(f"cycle +{cy} quarter {q}: ", " ".join(L)[:900])
    print("   next", f"{s.addr():03X}", "IR", f"{s.ir():02X}", "cell", g(Q), g(nQ))
