# watch rarely-changing RAM nibbles during a fixed-joystick game
import sys, importlib.util, collections
spec = importlib.util.spec_from_file_location("nr", sys.argv[1] + "/nupogodi_run.py"); nr = importlib.util.module_from_spec(spec); spec.loader.exec_module(nr)
sys.path.insert(0, sys.argv[1])
from sm5a_emu import rom_from_bits
HZ = 32768
c = nr.Handheld(rom_from_bits(sys.argv[2])); END = float(sys.argv[4])
script = sorted((float(t), k) for t, k in (it.split(":") for it in sys.argv[3].split(",")))
si = 0; hist = collections.defaultdict(list); prev = list(c.ram); k = 0; lastd = None
while c.ticks < END * HZ:
    t = c.ticks / HZ
    while si < len(script) and script[si][0] <= t: c.press(script[si][1]); si += 1
    c.step()
    if c.ticks >= k * HZ * 0.1:
        k += 1
        for i in range(0x80):
            if c.ram[i] != prev[i]: hist[i].append((round(t, 1), c.ram[i]))
        prev = list(c.ram)
        d = "".join(f"{x:X}" for x in c.frames[-1][1]) if c.frames else ""
        if d != lastd: hist["dig"].append((round(t, 1), d)); lastd = d
print("digits:", hist.pop("dig"))
for i in sorted(hist, key=lambda q: len(hist[q])):
    if 1 <= len(hist[i]) <= 14: print(f"{i:02X}: " + " ".join(f"{t}>{v:X}" for t, v in hist[i]))
