# visible segments in clock mode over 24 h (halt skip); print non-digit segment changes vs displayed time
import sys, importlib.util, numpy as np
spec = importlib.util.spec_from_file_location("nr", sys.argv[1] + "/nupogodi_run.py"); nr = importlib.util.module_from_spec(spec); spec.loader.exec_module(nr)
sys.path.insert(0, sys.argv[1])
from sm5a_emu import rom_from_bits
HZ = 32768
c = nr.Handheld(rom_from_bits(sys.argv[2]))
def nm(i): return f"{'H1' if (i // 4) % 2 == 0 else 'H2'}.o{i // 8}.{i % 4}"
def adv(t):
    while c.ticks < t * HZ:
        if c.halt and not c.gamma and c.kval() == 0:
            n = max(1, min(0x8000 - c.div, int(t * HZ) - c.ticks)); c.div = (c.div + n) & 0x7fff; c.ticks += n
            if c.div == 0: c.gamma = 1
            continue
        c.step()
def visible(t0, dur=1.0):
    acc = np.zeros(72); n = 0; t = t0
    while t < t0 + dur:
        adv(t)
        if c.bp & 1:
            for o in range(9):
                for b in range(4):
                    acc[(o * 2) * 4 + b] += c.o[o] >> b & 1; acc[(o * 2 + 1) * 4 + b] += c.ox[o] >> b & 1
        n += 1; t += 1 / 1024
    return acc / n
prev = None; DIG = set(range(40, 64))
for k in range(0, 24 * 6 + 1):
    t0 = 5 + k * 600
    v = visible(t0); on = {i for i in range(72) if v[i] > 0.5}; blink = {i for i in range(72) if 0.1 < v[i] <= 0.5}
    d = "".join(f"{x:X}" for x in c.frames[-1][1]) if c.frames else ""
    nd = sorted(i for i in on if i not in DIG)
    if nd != prev or k % 36 == 0:
        print(f"t={t0 / 3600:5.2f}h dig {d} on: {[nm(i) for i in nd]} blink: {[nm(i) for i in sorted(blink)]} 05-07 MX: {[nm(i) for i in sorted(on & {40, 44, 48, 52, 56, 60})]}")
    prev = nd
