import sys; sys.path.insert(0, "../t"); from cosim import *
c = Co("../out/simk_t114i.json"); c.load("../out/h345090.pkl"); t0 = time.time(); r = c.r; KEY = {}
for i in range(120000):
    d0 = r.div; ok = c.cyc(KEY.get(i))
    if getattr(c, "woke", None) and len(c.woke) != globals().get("nw", 0): nw = len(c.woke); print("cycle", i, "woke up; chip minus reference (cycles):", c.woke[-1], "div of the reference", hex(r.div))
    if not ok:
        q = r.seq; print(f"DIFFERENCE at {i}: chip {c.s.addr():03X}:{c.s.ir():02X} reference", [f"{fold(x):03X}" if x >= 0 else "zz" for x in q[c.pos - 3:c.pos + 6]]); break
print("cycles", i + 1, f"{time.time() - t0:.0f} s", "wakes", getattr(c, "woke", None))
