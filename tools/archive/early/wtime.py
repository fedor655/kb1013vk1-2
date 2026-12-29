# timing of W-register writes inside display frames (ticks relative to frame start)
import sys, importlib.util
spec = importlib.util.spec_from_file_location("nr", sys.argv[1] + "/nupogodi_run.py"); nr = importlib.util.module_from_spec(spec); spec.loader.exec_module(nr)
sys.path.insert(0, sys.argv[1])
from sm5a_emu import rom_from_bits
HZ = 32768
class T(nr.Handheld):
    def __init__(self, rom): self.ev = []; self.rec = False; super().__init__(rom)
    def execute(self):
        op = self.op
        if self.rec and op in (0x5d, 0x62, 0x63, 0x5c, 0x60, 0x03, 0x59, 0x61):
            self.ev.append((self.ticks, {0x5d: "D", 0x62: "R", 0x63: "S", 0x5c: "TW", 0x60: "CN", 0x03: "BP", 0x59: "PTW", 0x61: "PD"}[op], self.prev_pc))
        super().execute()
c = T(rom_from_bits(sys.argv[2]))
def adv(t):
    while c.ticks < t * HZ: c.step()
c.press("+gamea"); adv(1.3); c.press("-gamea"); c.press("+rd"); adv(5); c.rec = True; adv(5.3)
t0 = None; line = []
for t, k, pc in c.ev:
    if t0 is None: t0 = t
    line.append(f"{k}@{t - t0}")
    if k == "TW": print(" ".join(line)); line = []; t0 = None
