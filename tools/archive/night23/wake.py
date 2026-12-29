import sys; sys.path.insert(0, "../t"); from lock import *
seed, A, B = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]); K = player(seed, 2000000); c = Lock("../out/simk_t114i.json"); c.begin(); s = c.s; S = [s.S, s.R, s.B, s.b]
for i in range(A): assert not c.one(K.get(i)), i
c.save("../out/wake.pkl"); Q0 = s.quarter; rec = []
def q(): Q0(); rec.append("".join(str(s.get(n)) for n in S) + "/" + str(1 - s.get(c.GM)))
s.quarter = q
for i in range(A, B):
    rec.clear(); e = c.one(K.get(i)); print(i, f"{s.addr():03X}:{s.ir():02X}", " ".join(rec), "K", c.kv, "R pads", [s.get(n) for n in c.scan[1:]], "div", hex(c.top), "ref", f"{fold(c.r.pc):03X}", c.last, "halt", int(c.r.halt), "g", c.r.gamma, "cb", c.r.cb, ("key " + K[i]) if i in K else "", e or "")
    if e: 
        for j in range(6): rec.clear(); [s.quarter() for _ in range(4)]; print("   next", f"{s.addr():03X}:{s.ir():02X}", " ".join(rec))
        break
