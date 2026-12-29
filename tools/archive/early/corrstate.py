"""corrstate.py <snap.npz> [regs=BL,BM,ACC,C] [lags=0,1,2,3] [thr=0.97] [skip0=4]: nets whose value in a quarter equals
(or is the complement of) a bit of an emulator register, with the register taken L fetches earlier.
State per fetch index i = the emulator state right after the step that fetched i (carried over param bytes)."""
import sys, os, collections
import numpy as np
P = r"D:/kb1013vk1-2"
sys.path.insert(0, os.path.join(P, "tools"))
from sm5a_emu import SM5A, rom_from_bits
opt = dict(x.split("=", 1) for x in sys.argv[2:] if "=" in x)
z = np.load(sys.argv[1]); snaps = z["snaps"]; nets = z["nets"]; n = snaps.shape[0]
rom = rom_from_bits(os.path.join(P, "chip", "rom", "rom_bits.npy"))
recs = []
class Rec(SM5A):
    def rom_r(self, pc):
        recs.append(pc); return super().rom_r(pc)
cpu = Rec(rom); cpu.reset()
st = {}
while len(recs) < n + 2:
    n0 = len(recs); cpu.step()
    s = dict(BL=cpu.bl, BM=cpu.bm, ACC=cpu.acc, C=int(getattr(cpu, "c", 0)))
    for j in range(n0, len(recs)): st[j] = s
regs = opt.get("regs", "BL,BM,ACC,C").split(","); width = dict(BL=4, BM=2, ACC=4, C=1)
lags = [int(v) for v in opt.get("lags", "0,1,2,3").split(",")]
thr = float(opt.get("thr", 0.97)); s0 = int(opt.get("skip0", 4))
res = collections.defaultdict(list)
for L in lags:
    idx = np.arange(max(s0, L), n)
    for r in regs:
        for k in range(width[r]):
            want = np.array([(st[i - L][r] >> k) & 1 for i in idx], np.uint8)
            if want.min() == want.max(): continue
            for q in range(4):
                v = snaps[idx, q, :]
                m = (v == want[:, None]).mean(0); mc = (v == 1 - want[:, None]).mean(0)
                for j in np.nonzero(m >= thr)[0]: res[(r, k)].append((int(nets[j]), q, L, "+", round(float(m[j]), 3)))
                for j in np.nonzero(mc >= thr)[0]: res[(r, k)].append((int(nets[j]), q, L, "-", round(float(mc[j]), 3)))
for (r, k), lst in sorted(res.items()):
    by = collections.defaultdict(list)
    for net, q, L, pol, m in lst: by[(net, pol)].append((L, q, m))
    print(f"== {r}{k}: {len(by)} nets")
    for (net, pol), v in sorted(by.items(), key=lambda kv: (-len(kv[1]), kv[0]))[:40]:
        print(f"   {pol}{net}: " + " ".join(f"L{L}q{q}:{m}" for L, q, m in sorted(v)))
