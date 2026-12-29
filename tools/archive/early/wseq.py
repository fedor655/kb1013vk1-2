# sequence of W-register writes between TWs (DTW/PDTW/WR/WS/PTW/TW) in clock and game modes
import sys, importlib.util, collections
spec = importlib.util.spec_from_file_location("nr", sys.argv[1] + "/nupogodi_run.py"); nr = importlib.util.module_from_spec(spec); spec.loader.exec_module(nr)
sys.path.insert(0, sys.argv[1])
from sm5a_emu import rom_from_bits, disasm
HZ = 32768
class W(nr.Handheld):
    def __init__(self, rom): self.seq = []; self.pat = collections.Counter(); self.rec = False; super().__init__(rom)
    def execute(self):
        op = self.op
        if self.rec and op in (0x5d, 0x61, 0x62, 0x63, 0x59, 0x5c, 0x03, 0x60):
            nm = {0x5d: "DTW", 0x61: "PDTW", 0x62: "WR", 0x63: "WS", 0x59: "PTW", 0x5c: "TW", 0x03: "ATBP", 0x60: "COMCN"}[op]
            self.seq.append(f"{nm}({self.acc:X})" if op in (0x5d, 0x61, 0x62, 0x63, 0x03) else nm)
            if op == 0x5c: self.pat[" ".join(s.split("(")[0] for s in self.seq)] += 1; self.seq = []
        super().execute()
c = W(rom_from_bits(sys.argv[2]))
def adv(t):
    while c.ticks < t * HZ: c.step()
adv(2); c.rec = True; adv(4); print("clock mode patterns:", dict(c.pat)); c.pat.clear()
c.press("+gamea"); adv(4.3); c.press("-gamea"); adv(5); c.pat.clear(); c.seq = []; adv(20)
print("game patterns:"); 
for k, v in c.pat.most_common(8): print(f"  {v:4d}  {k}")
