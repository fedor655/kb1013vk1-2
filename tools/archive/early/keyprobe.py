# which RAM nibbles / digits change for key combos (hold A, tap B x3); fast-forwards halt
import sys, copy
sys.path.insert(0, sys.argv[1])
import importlib.util
spec = importlib.util.spec_from_file_location("nr", sys.argv[1] + "/nupogodi_run.py"); nr = importlib.util.module_from_spec(spec); spec.loader.exec_module(nr)
from sm5a_emu import rom_from_bits
HZ = 32768
def adv(c, t):
    while c.ticks < t * HZ:
        if c.halt and c.kval() == 0 and not c.gamma:
            n = min(0x8000 - c.div, int(t * HZ) - c.ticks)
            if n <= 0: n = 1
            c.div = (c.div + n) & 0x7fff; c.ticks += n
            if c.div == 0: c.gamma = 1
            continue
        c.step()
base = nr.Handheld(rom_from_bits(sys.argv[2])); adv(base, 3.0)
keys = ["time", "gameb", "gamea", "alarm", "rd", "ru", "ld", "lu"]
def dig(c): return "".join(f"{d:X}" for d in c.frames[-1][1]) if c.frames else ""
ref = copy.deepcopy(base); adv(ref, 9.0)
print("idle 3->9 s: digits", dig(ref), "RAM changed:", [f"{i:02X}" for i in range(0x80) if ref.ram[i] != base.ram[i]])
for a in keys:
    for b in [None] + keys:
        if b == a: continue
        c = copy.deepcopy(base); c.press("+" + a); t = 3.5
        if b:
            for k in range(3):
                adv(c, t); c.press("+" + b); adv(c, t + 0.3); c.press("-" + b); t += 0.6
        adv(c, 6.0); c.press("-" + a); adv(c, 9.0)
        ch = [f"{i:02X}:{base.ram[i]:X}>{c.ram[i]:X}" for i in range(0x80) if c.ram[i] != ref.ram[i]]
        print(f"hold {a:5s} tap {str(b):5s}: digits {dig(c):8s} RAM vs idle: {' '.join(ch)}")
