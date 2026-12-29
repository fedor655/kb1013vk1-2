"""ramcmp.py nl state cycles : every RAM cell against the reference; first writes that differ"""
import sys; sys.path.insert(0, "../t"); from simlib import *; import itertools
s = Sim(sys.argv[1]); s.load(sys.argv[2]); N = int(sys.argv[3]); rst = s.dev(8043, 1320.5)["g"]; s9 = s.dev(6674, 3058.5)["d"]; n9 = 0
while s.get(rst) == 0 and s.n < 9000:
    was = s.get(s9); s.quarter()
    if was == 0 and s.get(s9) == 1: n9 = s.n
while s.q: s.quarter()
seq, ops = [], []
class Rec(SM5A):
    def rom_r(self, pc): seq.append(pc & 0x7ff); return super().rom_r(pc)
cpu = Rec(s.rom); cpu.reset(); cpu.div = (0x4000 + 2 * (s.n - 1 - n9)) & 0x7fff; rams = []; info = []
while len(seq) < N + 8:
    n0 = len(seq); sk = cpu.skip; a0, m0, l0 = cpu.acc, cpu.bm, cpu.bl; cpu.step(); r = list(cpu.ram)
    for _ in range(len(seq) - n0): rams.append(r); info.append((("(skip) " if sk else "") + disasm(cpu.op, cpu.param).split(";")[0].strip(), a0, m0, l0, cpu.acc, cpu.bm, cpu.bl, cpu.div))
C = json.load(open("../out/rammap.json")); ix = {int(v): i for i, v in enumerate(s.c.net)}; col = [ix[c["q"]] for c in C]; ys = sorted({c["wp"][0] for c in C}, key=lambda w: next(c["y"] for c in C if c["wp"][0] == w)); xs = sorted({c["bl"][0] for c in C}, key=lambda b: next(c["x"] for c in C if c["bl"][0] == b))
row = {w: 12 - i for i, w in enumerate(ys)}; clm = {b: i for i, b in enumerate(xs)}; cell = {(row[c["wp"][0]], clm[c["bl"][0]]): i for i, c in enumerate(C)}
V = np.zeros((N, len(C)), np.uint8)
for i in range(N): s.cycle(); V[i] = s.c.state()[col]
R = np.array(rams, np.uint8)
# shift between the end of the chip's cycle i and the reference
best = {}
for b in range(4):
    for bm in range(5):
        for k in range(20):
            for inv in (0, 1):
                for sh in (0, 1, 2):
                    I = np.arange(5, N - 1); w = [(V[I, cell[(bl, k)]] ^ inv == (R[I + 1 - sh, (bm << 4) | bl] >> b & 1)).mean() for bl in range(13)]
                    z = (round(float(np.median(w)), 5), round(float(np.mean(w)), 5)); best.setdefault((b, bm), []).append((z, k, inv, sh))
mp = {}
for (b, bm), l in best.items():
    l.sort(key=lambda z: (-z[0][0], -z[0][1])); print(f"bit {b} BM {bm}:", l[:4])
json.dump({f"{b}.{bm}": l[0][1:] for (b, bm), l in best.items()}, open("../out/rambest.json", "w")); np.savez("../out/ramtrace.npz", V=V, R=R)
MAP = {}
for bm in range(5): MAP[(3, bm)] = bm; MAP[(1, bm)] = 9 - bm; MAP[(2, bm)] = 10 + bm; MAP[(0, bm)] = 19 - bm
W = np.zeros((N, 0x50), np.uint8)
for (b, bm), k in MAP.items():
    for bl in range(13): W[:, (bm << 4) | bl] |= V[:, cell[(bl, k)]] << b
np.savez("../out/ramtrace.npz", W=W, R=R); D = [(bm << 4) | bl for bm in range(5) for bl in range(13)]
print("---- digits: the chip after cycle i against the reference after step i+1"); prev = set(); shown = 0
for i in range(2, N - 1):
    bad = {a for a in D if W[i, a] != R[i + 1, a] and W[i, a] != R[i, a]}
    for a in sorted(bad - prev):
        if shown < 40: print(f"  step {i + 1}: M{a >> 4}.{a & 15:X} chip {W[i, a]:X} reference {R[i + 1, a]:X} | {info[i + 1]} before: {info[i]}"); shown += 1
    prev = bad
bad = [a for a in D if W[N - 1, a] != R[N, a]]; print("at the end wrong digits:", [(f"{a >> 4}.{a & 15:X}", int(W[N - 1, a]), int(R[N, a])) for a in bad])
ch = [(i, a) for a in D for i in range(3, N) if W[i, a] != W[i - 1, a] and R[i, a] == R[i - 1, a] and R[min(N, i + 1), a] == R[i, a] and R[i - 1, a] == R[i - 2, a]]; print("changes of the chip without a write in the reference:", [(i, f"{a >> 4}.{a & 15:X}", int(W[i - 1, a]), int(W[i, a]), info[i][0]) for i, a in sorted(ch)][:30])
wr = [(i, a) for a in D for i in range(2, N) if R[i, a] != R[i - 1, a]]; print("writes in the reference:", len(wr)); [print("  ", i, f"M{a >> 4}.{a & 15:X} ref {R[i - 1, a]:X}->{R[i, a]:X} chip {W[i - 2, a]:X}->{W[i, a]:X}", info[i][0]) for i, a in sorted(wr) if i > 100]
