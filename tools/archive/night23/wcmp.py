"""wcmp.py nl load.pkl keys cycles [verbose] : W' of the chip (36 nets of the shift chains) against the reference after every change"""
import sys; sys.path.insert(0, "../t"); from cosim import *
c = Co(sys.argv[1]); c.load(sys.argv[2]) if sys.argv[2] != "boot" else c.start("../out/stk.npz"); KEY = dict((int(a.split(":")[0]), a.split(":")[1]) for a in sys.argv[3].split("/") if ":" in a); N = int(sys.argv[4]); d = c.s.dev; r = c.r
W1 = {k: d(v[1], v[2], v[0])[v[3]] for k, v in json.load(open("../out/wprime.json")).items()}; OX = [[W1[f"{j}.{b}"] for j in range(9)] for b in range(4)]
print("nets", OX); hist = collections.deque(maxlen=8); last = None
for i in range(N):
    assert c.cyc(KEY.get(i)), c.step(); hist.append((tuple(r.ox), disasm(r.op, r.param).split(";")[0], r.acc, r.mx, r.bp)); w = tuple(sum(c.s.get(OX[b][j]) << b for b in range(4)) for j in range(9))
    if w != last and i >= int(sys.argv[5] if len(sys.argv) > 5 else 0): print(f"{i:6d} {c.s.ir():02X} chip W' {' '.join(f'{x:04b}' for x in w)}   ref {' '.join(f'{x:04b}' for x in r.ox)}", "same" if w == tuple(r.ox) else "", hist[-1][1:]); last = w
