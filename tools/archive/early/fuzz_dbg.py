# random key fuzzing with long idle periods (halt fast-forward); coverage + anomalies + sound
# usage: fuzz.py tools rom_bits seed hours out.json
import sys, random, json, importlib.util, collections
spec = importlib.util.spec_from_file_location("nr", sys.argv[1] + "/nupogodi_run.py"); nr = importlib.util.module_from_spec(spec); spec.loader.exec_module(nr)
sys.path.insert(0, sys.argv[1])
from sm5a_emu import rom_from_bits
HZ = 32768
class F(nr.Handheld):
    def __init__(self, rom):
        self.cov = set(); self.anom = collections.Counter(); self.flag = {}
        super().__init__(rom)
    def execute(self):
        op = self.op; self.cov.add(self.prev_pc)
        if op in (0x6e, 0x6f) and not self.rsub: self.anom[f"RTN in main {self.prev_pc >> 6}:{self.prev_pc & 63:02X}"] += 1
        if op == 0x5e and self.param not in (0, 4): self.anom[f"5E {self.param:02X} at {self.prev_pc >> 6}:{self.prev_pc & 63:02X}"] += 1
        super().execute()
seed = int(sys.argv[3]); HOURS = float(sys.argv[4]); random.seed(seed)
c = F(rom_from_bits(sys.argv[2])); piezo = 0; tog = collections.Counter(); events = []
keys = list(nr.BTN)
def adv(t_end):
    global piezo
    while c.ticks < t_end * HZ:
        if c.halt and not c.gamma and c.kval() == 0:
            n = max(1, min(0x8000 - c.div, int(t_end * HZ) - c.ticks))
            c.div = (c.div + n) & 0x7fff; c.ticks += n
            if c.div == 0: c.gamma = 1
            continue
        c.step()
        if (c.r & 1) != piezo: piezo ^= 1; tog[int(c.ticks / HZ)] += 1
t = 1.0; last_flag = 0
while t < HOURS * 3600:
    r = random.random()
    if r < 0.08:                                  # long idle: minutes to an hour
        t += random.choice([60, 300, 900, 3600]); adv(t)
    else:
        a = random.choice(keys); held = random.choice([0.1, 0.3, 1.0, 3.0]); log0 = (round(t, 1), a, held, c.ram[0x39], c.ram[0x3a])
        if random.random() < 0.3:                 # chord: hold a, tap b
            b = random.choice(keys); print("  chord", round(t, 1), a, "+", b, held); c.press("+" + a); adv(t + 0.2); c.press("+" + b); adv(t + 0.2 + held)
            c.press("-" + b); adv(t + 0.4 + held); c.press("-" + a); t += 0.6 + held
        else:
            c.press("+" + a); adv(t + held); c.press("-" + a); t += held + 0.2
        adv(t); t += random.choice([0.2, 1.0, 5.0]); adv(t)
        if t < 90: print("act", log0, "chord" if 'b' in dir() and False else "", "-> 39=%X 3A=%X" % (c.ram[0x39], c.ram[0x3a]), "dig", "".join(f"{d:X}" for d in c.frames[-1][1]) if c.frames else "")
    f = c.ram[0x3a] >> 2 & 1
    if f != last_flag: events.append((round(t), "3A.2=" + str(f))); last_flag = f
# sound summary: seconds with many toggles outside game play are candidate alarm rings
loud = sorted(s for s, n in tog.items() if n > 200)
json.dump({"cov": sorted(c.cov), "anom": dict(c.anom), "illegal": c.illegal, "events": events, "loud": loud[:2000]}, open(sys.argv[5], "w"))
pages = collections.Counter(a >> 6 for a in c.cov)
print(f"seed {seed}: t={c.ticks / HZ / 3600:.2f} h cov {len(c.cov)} illegal {c.illegal} anom {dict(c.anom)} 3A.2 events {events[:6]} loud-seconds {len(loud)}; p24 {pages[24]} p25 {pages[25]} p26 {pages[26]}")
