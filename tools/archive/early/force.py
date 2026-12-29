# force RAM flags and watch: coverage of pages 24-26, anomalies, sound, digits
# usage: force.py tools rom keys "t:addr|mask,..." END out.json
import sys, json, collections, importlib.util
spec = importlib.util.spec_from_file_location("nr", sys.argv[1] + "/nupogodi_run.py"); nr = importlib.util.module_from_spec(spec); spec.loader.exec_module(nr)
sys.path.insert(0, sys.argv[1])
from sm5a_emu import rom_from_bits
HZ = 32768
class F(nr.Handheld):
    def __init__(self, rom):
        self.cov = set(); self.anom = collections.Counter(); super().__init__(rom)
    def execute(self):
        op = self.op; self.cov.add(self.prev_pc)
        if op in (0x6e, 0x6f) and not self.rsub: self.anom[f"RTN in main {self.prev_pc >> 6}:{self.prev_pc & 63:02X}"] += 1
        if op == 0x5e and self.param not in (0, 4): self.anom["bad 5E"] += 1
        super().execute()
c = F(rom_from_bits(sys.argv[2]))
ev = []
for it in sys.argv[3].split(","):
    if it: t, k = it.split(":"); ev.append((float(t), "key", k))
for it in sys.argv[4].split(","):
    if it: t, am = it.split(":"); a, m = am.split("|"); ev.append((float(t), "ram", (int(a, 16), int(m, 16))))
ev.sort(); END = float(sys.argv[5]); piezo = 0; tog = collections.Counter(); lastd = None; out = []
for i in range(len(ev) + 1):
    tn = ev[i][0] if i < len(ev) else END
    while c.ticks < tn * HZ:
        if c.halt and not c.gamma and c.kval() == 0:
            n = max(1, min(0x8000 - c.div, int(tn * HZ) - c.ticks)); c.div = (c.div + n) & 0x7fff; c.ticks += n
            if c.div == 0: c.gamma = 1
            continue
        p0 = c.pc >> 6; c.step()
        if (c.r & 1) != piezo: piezo ^= 1; tog[int(c.ticks / HZ)] += 1
        d = "".join(f"{x:X}" for x in c.frames[-1][1]) if c.frames else ""
        if d != lastd: out.append(f"t={c.ticks / HZ:.1f} dig {d} 39={c.ram[0x39]:X} 3A={c.ram[0x3a]:X}"); lastd = d
    if i < len(ev):
        t, kind, v = ev[i]
        if kind == "key": c.press(v)
        else: c.ram[v[0]] |= v[1]; out.append(f"t={t} force RAM {v[0]:02X} |= {v[1]:X} -> {c.ram[v[0]]:X}")
pg = collections.Counter(a >> 6 for a in c.cov)
print("\n".join(out[:40]))
print("sound seconds:", sorted(tog.items())[:30])
print("anom", dict(c.anom), "illegal", c.illegal, "pages 24/25/26:", pg[24], pg[25], pg[26])
json.dump({"cov": sorted(c.cov)}, open(sys.argv[6], "w"))
