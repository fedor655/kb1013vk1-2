# LCD segment duty cycles: sample (W, W') every 32 ticks (1 kHz, as MAME lcd_update), per 50 ms windows
import sys, importlib.util, collections, numpy as np
spec = importlib.util.spec_from_file_location("nr", sys.argv[1] + "/nupogodi_run.py"); nr = importlib.util.module_from_spec(spec); spec.loader.exec_module(nr)
sys.path.insert(0, sys.argv[1])
from sm5a_emu import rom_from_bits
HZ = 32768
c = nr.Handheld(rom_from_bits(sys.argv[2])); END = float(sys.argv[4])
script = sorted((float(t), k) for t, k in (it.split(":") for it in sys.argv[3].split(",") if it))
si = 0; nxt = 32; win = []; acc = np.zeros(72); ns = 0; wend = int(0.05 * HZ)
def segs():
    v = np.zeros(72)
    if c.bp & 1:
        for o in range(9):
            for b in range(4):
                v[(o * 2 + 0) * 4 + b] = c.o[o] >> b & 1
                v[(o * 2 + 1) * 4 + b] = c.ox[o] >> b & 1
    return v
while c.ticks < END * HZ:
    t = c.ticks / HZ
    while si < len(script) and script[si][0] <= t: c.press(script[si][1]); si += 1
    c.step()
    while c.ticks >= nxt:
        acc += segs(); ns += 1; nxt += 32
        if nxt >= wend:
            win.append(acc / ns); acc = np.zeros(72); ns = 0; wend += int(0.05 * HZ)
W = np.array(win); np.save(sys.argv[5], W)
h = np.histogram(W.ravel(), bins=[0, 0.01, 0.1, 0.3, 0.45, 0.55, 0.7, 0.9, 0.99, 1.01])[0]
print("duty histogram (0,.01,.1,.3,.45,.55,.7,.9,.99,1):", h)
