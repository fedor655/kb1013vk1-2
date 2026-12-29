"""state.py nl state cycles [show=40] [k1=.. ] : accumulator, whole RAM of the chip against the reference step by step; prints every place where they begin to differ (cells never written by the program are ignored)"""
import sys; sys.path.insert(0, "../t"); from simlib import *
opt = dict(a.split("=") for a in sys.argv[4:]); s = Sim(sys.argv[1]); s.load(sys.argv[2]); N = int(sys.argv[3]); rst = s.dev(8043, 1320.5)["g"]; s9 = s.dev(6674, 3058.5)["d"]; n9 = 0
while s.get(rst) == 0 and s.n < 9000:
    was = s.get(s9); s.quarter()
    if was == 0 and s.get(s9) == 1: n9 = s.n
while s.q: s.quarter()
AC = [s.dev(x, y, "n", 1)["d"] for x, y in ((5105, 3278.5), (5733, 3281.5), (6105.5, 3282.5), (6643.5, 3284.5))]; C = json.load(open("../out/rammap.json"))
def order(key, pos): return sorted({c[key][0] for c in C}, key=lambda w: np.mean([c[pos] for c in C if c[key][0] == w]))
ROW = {w: 12 - i for i, w in enumerate(order("wp", "y"))}; COL = {b: i for i, b in enumerate(order("bl", "x"))}; Q = {(ROW[c["wp"][0]], COL[c["bl"][0]]): c["q"] for c in C}; K = lambda b, bm: (bm, 9 - bm, 10 + bm, 19 - bm)[b]
CELL = {(bm << 4) | bl: [Q[(bl, K(b, bm))] for b in range(4)] for bm in range(5) for bl in range(13)}
seq = []; written = {}
class Rec(SM5A):
    def rom_r(self, pc): seq.append(pc & 0x7ff); return super().rom_r(pc)
    def ram_w(self, v): written.setdefault(self.ram_addr(self.bm, self.bl), len(seq)); super().ram_w(v)
cpu = Rec(s.rom); cpu.reset(); cpu.div = (0x4000 + 2 * (s.n - 1 - n9)) & 0x7fff; info = []
while len(seq) < N + 8:
    n0 = len(seq); sk = cpu.skip; cpu.step(); r = bytes(cpu.ram)
    for _ in range(len(seq) - n0): info.append((("(skip) " if sk else "") + disasm(cpu.op, cpu.param).split(";")[0].strip(), cpu.acc, r, cpu.bm, cpu.bl, int(cpu.skip), cpu.c, cpu.div))
f = lambda q: q if q < 0x700 else 0x700 | (q & 63); shown = 0; prev = set(); first = None
for i in range(N):
    s.cycle(); ad = s.addr()
    if i == 0: k0 = next(k for k in range(1, 8) if f(seq[k]) == ad)
    j = k0 + i - 1; o = info[j]; a = sum((1 - s.get(n)) << b for b, n in enumerate(AC)); bad = set()                      # the accumulator shows the result of the step before, the RAM that of this step
    if a != info[j - 1][1]: bad.add("ACC")
    for d, w in written.items():
        if w <= j and sum(s.get(n) << b for b, n in enumerate(CELL[d])) != o[2][d]: bad.add(d)
    if f(seq[k0 + i]) != ad: bad.add("PC")
    for z in sorted(bad - prev, key=str):
        if j >= int(opt.get("after", 0)) and shown < int(opt.get("show", 40)):
            shown += 1; print(f"step {j} (cycle {s.n - 1}) {'M%X.%X' % (z >> 4, z & 15) if isinstance(z, int) else z}: chip", f"{sum(s.get(n) << b for b, n in enumerate(CELL[z])):X} ref {o[2][z]:X}" if isinstance(z, int) else f"{a:X} ref {info[j - 1][1]:X}" if z == "ACC" else f"{ad:03X} ref {f(seq[k0 + i]):03X}", f"| before {info[j - 2][0]}; {info[j - 1][0]}; now {o[0]}  B {o[3]}.{o[4]:X} C {o[6]} skip {o[5]}")
    prev = bad
    if "PC" in bad: break
print("compared", i + 1, "steps; wrong at the end:", [("%X.%X" % (z >> 4, z & 15) if isinstance(z, int) else z) for z in prev])
