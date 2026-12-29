"""feed.py : the processor alone: bytes are put on the eight ROM data nodes directly, whatever the address is"""
import sys; sys.path.insert(0, "../t"); from simlib import *
class Feed(Sim):
    def start(s):                                        # leave the reset at once: release the latch by its set input
        s.load("../out/st8180.npz")
        while s.n < 8189: s.byte(0)                      # the reset ends at cycle 8188 with SKIP in the instruction register
    def byte(s, b):
        """one cycle: address registers after it; the byte is in the IR during the NEXT cycle"""
        s.quarter()                                      # q0: the IR takes the byte given before
        s.quarter()                                      # q1
        for k, r in enumerate(s.IR): s.c.drive(r["DATA"], b >> k & 1)
        s.quarter(); s.quarter()
        out = sum((s.get(o) or 0) << k for k, (o, x) in enumerate(s.PG)), sum((s.get(o) or 0) << k for k, (o, x) in enumerate(s.PL))
        return out
    def seq(s, B): return [s.byte(b) + (s.ir(),) for b in B]
if __name__ == "__main__":
    s = Feed("a113inv.json"); s.start(); f = lambda q: f"[IR {q[2]:02X}: CA {q[0] >> 4} PU {q[0] & 15:04b} PL {q[1]:06b}]"
    s.seq([0, 0, 0])
    for x in (0, 1, 2, 4, 8, 15, 5): r = s.seq([0x70 | x, 0x80 | 0x15, 0, 0]); print(f"SSR {x:X} ({x:04b}); TR 15 (010101):", " ".join(f(q) for q in r))
    r = s.seq([0xC0 | 0x15, 0, 0x6E, 0, 0, 0]); print("TRS 15, SKIP, RTN:", " ".join(f(q) for q in r))
