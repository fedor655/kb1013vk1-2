"""free.py nl.json [cycles=2000] [state=in.npz] [save=out.npz at the end of the reset] [show=20] : the netlist alone against the reference, from the end of the reset; nothing is forced after the reset pulse"""
import sys; sys.path.insert(0, "../t"); from simlib import *; import time
opt = dict(a.split("=", 1) for a in sys.argv[2:]); s = Sim(sys.argv[1], iters=int(opt.get("iters", 6000)), phys=(lambda v: v if v == "role" else float(v))(opt.get("phys", "role"))); t0 = time.time(); rst = s.dev(8043, 1320.5)["g"]
if "state" in opt: s.load(opt["state"])
else:
    s.boot()
    while s.n < 8150: s.cycle()
    s.save(opt.get("save", "../out/stp.npz"))
s9 = s.dev(6674, 3058.5)["d"]; n9 = None                      # last stage of the divider: 1 from the middle of the second on
while s.get(rst) == 0 and s.n < 9000:
    was = s.get(s9); s.quarter()
    if was == 0 and s.get(s9) == 1: n9 = s.n
while s.q: s.quarter()
print("reset over at cycle", s.n, f"{time.time() - t0:.1f} s, unsettled halves {s.un}")
recs = []
class Rec(SM5A):
    def rom_r(self, pc): recs.append(pc & 0x7ff); return super().rom_r(pc)
cpu = Rec(s.rom); cpu.reset(); N = int(opt.get("cycles", 2000)); K0 = s.n - 1
if n9 is not None: cpu.div = (0x4000 + 2 * (K0 - n9) + int(opt.get("doff", 0))) & 0x7fff; print(f"divider of the chip: the last stage rose at cycle {n9}; the reference starts with div {cpu.div:04X}")
if "gamma" in opt: cpu.gamma = int(opt["gamma"])
while len(recs) < N + 4: cpu.step()
ad = [q if q < 0x700 else 0x700 | (q & 63) for q in recs]; byte = [int(s.rom[q]) for q in ad]
# align: the chip's address after the cycle in which the first byte (3C0) is in the instruction register
log = []; first = None; bad = 0; un0 = s.un
for i in range(N):
    s.cycle(); a = s.addr(); a = a if a < 0x700 else 0x700 | (a & 63); x = s.ir(); log.append((a, x))
    if first is None and i < 6:
        for k in range(1, 8):
            if a == ad[k] and x == byte[k - 1]: first = i - k + 1; print(f"aligned: step {k} = {a:03X} at cycle", s.n - 1); break
    if first is not None:
        k = i - first + 1
        if a != ad[k] or x != byte[k - 1]:
            bad += 1
            if bad == 1: print(f"FIRST DIFFERENCE at step {k} (cycle {s.n - 1}): chip {a:03X} IR {x:02X}, reference {ad[k]:03X} byte {byte[k - 1]:02X}"); f0 = k
            if bad > int(opt.get("bad", 1)): break
n = (i - first + 1) if first is not None else 0; print("steps compared", n, "wrong", bad, f"{time.time() - t0:.1f} s, unsettled halves {s.un - un0}, moving {s.moving.most_common(8)}")
if first is None: print("not aligned; chip:", " ".join(f"{a:03X}:{x:02X}" for a, x in log[:12]), "| reference:", " ".join(f"{a:03X}:{b:02X}" for a, b in zip(ad[:12], byte)))
elif bad:
    for k in range(max(1, f0 - int(opt.get("show", 12))), f0 + 3):
        j = k + first - 1
        if 0 <= j < len(log): print(f"  step {k}: chip {log[j][0]:03X} IR {log[j][1]:02X} | reference {ad[k]:03X} IR {byte[k - 1]:02X} {disasm(byte[k - 1], byte[k])}")
