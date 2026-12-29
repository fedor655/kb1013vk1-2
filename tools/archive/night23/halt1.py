import sys; sys.path.insert(0, "../t"); from cosim import *
KEY = dict((int(a.split(":")[0]), a.split(":")[1]) for a in "12000:+gamea/17000:-gamea/60000:+ru/64000:-ru/80000:+lu/90000:-lu/100000:+rd/110000:-rd/120000:+ld/135000:-ld/150000:+ru/170000:-ru/180000:+lu/200000:-lu/210000:+rd/235000:-rd/240000:+ld/260000:-ld/270000:+ru/290000:-ru/300000:+lu/330000:-lu/340000:+time/345000:-time/360000:+gameb/365000:-gameb".split("/"))
c = Co("../out/simk_t114i.json"); c.start("../out/stk.npz"); s = c.s; t0 = time.time()
for i in range(345090): assert c.cyc(KEY.get(i)), i
c.save("../out/h345090.pkl"); print("saved", c.step(), f"{time.time() - t0:.0f} s"); r = c.r; S = [s.S, s.R, s.B, s.b]; last = None
for i in range(345090, 345090 + 40000):
    q = []
    for _ in range(4): s.quarter(); q.append("".join(str(s.get(n)) for n in S))
    v = (s.addr(), s.ir(), tuple(q))
    if v != last: print(i, f"{v[0]:03X}:{v[1]:02X}", " ".join(q)) if i < 345160 or last is None or last[0] != v[0] and i < 345090 + 39000 and (i % 1 == 0) and cnt < 60 else None; cnt = globals().get("cnt", 0) + 1
    last = v
print("reference: halt", r.halt, "div", hex(r.div), "gamma", r.gamma)
