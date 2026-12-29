# lookahead bot: after every LCD change try the 4 wolf positions for H seconds, keep the one that
# scores earliest; logs score, LCD-change rate, coverage of pages, illegal ops
# usage: bot.py tools rom_bits.npy END key H seed out.json
import sys, copy, json, random, collections
sys.path.insert(0, sys.argv[1])
from sm5a_emu import SM5A, rom_from_bits
HZ = 32768
ROW = {"rd": 1, "ru": 2, "ld": 4, "lu": 8}
class HH(SM5A):
    def __init__(self, rom):
        self.rows = [0, 0, 0]; self.cur = []; self.last = (); self.cov = None
        super().__init__(rom, trs_field=1)
    def kval(self):
        mux = ((~self.r) & 0xe) >> 1
        return sum(self.rows[i] for i in range(3) if mux >> i & 1) & 0xf
    def execute(self):
        op = self.op
        if self.cov is not None: self.cov.add(self.prev_pc)
        if op == 0x6a: self.k = self.kval()
        if op == 0x5d: self.cur.append(self.acc)
        super().execute()
        if op == 0x5c: self.last = tuple(self.cur); self.cur = []
    def step(self):
        if self.halt: self.ext_wakeup = self.kval() != 0
        return super().step()
def score(c):
    d = c.last[-3:] if len(c.last) >= 3 else ()
    v = 0
    for x in d: v = v * 10 + (x if x <= 9 else 0)
    return v
def lcd(c): return tuple(c.o) + tuple(c.ox) + (c.bp,)
tools, romf, END, key, H, seed, out = sys.argv[1:8]; END = float(END); H = float(H); random.seed(int(seed))
cpu = HH(rom_from_bits(romf)); cpu.cov = set()
def run_until(c, t):
    while c.ticks < t * HZ: c.step()
run_until(cpu, 1.0); cpu.rows[2] |= {"gamea": 4, "gameb": 2}[key]; run_until(cpu, 1.3); cpu.rows[2] = 0
pos = "rd"; cpu.rows[1] = ROW[pos]
hist = []; STOP = True; first2a = None; log = []; prev_s = 0; prev_l = None; nch = 0; t0 = cpu.ticks; last2a = cpu.ram[0x2a]
while cpu.ticks < END * HZ:
    cpu.step()
    if cpu.op != 0x5c or cpu.skip: continue
    l = lcd(cpu)
    if l == prev_l: continue
    prev_l = l; nch += 1
    s0 = score(cpu)
    if first2a is None: first2a = cpu.ram[0x2a]
    if cpu.ram[0x2a] != last2a: log.append((round(cpu.ticks / HZ, 2), "2A=%X" % cpu.ram[0x2a])); last2a = cpu.ram[0x2a]
    if s0 != prev_s:
        log.append((round(cpu.ticks / HZ, 2), s0)); prev_s = s0
        if len(log) % 25 == 0: print(f"t={cpu.ticks / HZ:7.1f} score {s0} illegal {cpu.illegal}", flush=True)
    best = None
    for p in ("rd", "ru", "ld", "lu"):
        c = copy.copy(cpu); c.ram = list(cpu.ram); c.o = list(cpu.o); c.ox = list(cpu.ox); c.rows = [0, ROW[p], 0]
        c.cov = None; c.cur = list(cpu.cur)
        tend = cpu.ticks + H * HZ; tcatch = None; m0 = cpu.ram[0x2a]; miss = 0
        while c.ticks < tend:
            c.step()
            if c.ram[0x2a] > m0: miss = 1; break
            if c.op == 0x5c and score(c) != s0 and tcatch is None: tcatch = c.ticks
        k = (miss, 0 if tcatch else 1, tcatch or 0, 0 if p == pos else 1)
        if best is None or k < best[0]: best = (k, p)
    pos = best[1]; cpu.rows[1] = ROW[pos]
    hist.append((round(cpu.ticks / HZ, 2), pos, best[0][:3], "".join(f"{v:X}" for v in cpu.o) + " " + "".join(f"{v:X}" for v in cpu.ox)))
    if cpu.ram[0x2a] != first2a and STOP:
        print("MISS at", round(cpu.ticks / HZ, 2), "score", s0, "2A", cpu.ram[0x2a])
        for h in hist[-25:]: print("  ", h)
        break
pages = collections.Counter(a >> 6 for a in cpu.cov)
json.dump({"log": log, "cov": sorted(cpu.cov), "illegal": cpu.illegal, "lcd_changes": nch}, open(out, "w"))
print("END t", round(cpu.ticks / HZ, 1), "score", score(cpu), "catches", len(log), "illegal", cpu.illegal, "lcd changes", nch)
print("pages executed:", dict(sorted(pages.items())))
