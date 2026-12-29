# record visible LCD state (duty>0.5 over 50 ms windows) + joystick + score during a game with random joystick
import sys, random, importlib.util, numpy as np
spec = importlib.util.spec_from_file_location("nr", sys.argv[1] + "/nupogodi_run.py"); nr = importlib.util.module_from_spec(spec); spec.loader.exec_module(nr)
sys.path.insert(0, sys.argv[1])
from sm5a_emu import rom_from_bits
HZ = 32768
c = nr.Handheld(rom_from_bits(sys.argv[2])); END = float(sys.argv[3]); random.seed(int(sys.argv[4])); key = sys.argv[5]
POS = ["rd", "ru", "ld", "lu"]
def segs():
    v = np.zeros(72, np.uint8)
    if c.bp & 1:
        for o in range(9):
            for b in range(4):
                v[(o * 2) * 4 + b] = c.o[o] >> b & 1; v[(o * 2 + 1) * 4 + b] = c.ox[o] >> b & 1
    return v
rows = []; pos = 0; nextmove = 2.0; nxt = 32; acc = np.zeros(72); ns = 0; wend = int(0.05 * HZ)
c.press("+" + key)
while c.ticks < END * HZ:
    t = c.ticks / HZ
    if t > 1.3 and c.rows[2]: c.rows[2] = 0
    if t >= nextmove:
        pos = random.randrange(4); c.rows[1] = {"rd": 1, "ru": 2, "ld": 4, "lu": 8}[POS[pos]]; nextmove += random.choice([0.5, 1.0, 2.0])
    c.step()
    while c.ticks >= nxt:
        acc += segs(); ns += 1; nxt += 32
        if nxt >= wend:
            st = (acc / ns > 0.5).astype(np.uint8); acc[:] = 0; ns = 0; wend += int(0.05 * HZ)
            rows.append(np.concatenate([st, [pos, c.ram[0x07], c.ram[0x2a]]]))
            if c.ram[0x2a] > 2 and c.ram[0x2a] < 8: c.ram[0x2a] = 2
np.save(sys.argv[6], np.array(rows)); print("windows", len(rows))
