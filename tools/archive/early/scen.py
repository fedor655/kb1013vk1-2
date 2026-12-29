# scenario runner on top of mapsearch_lib: input matrix via R, digit frames, scripted key presses
import sys, importlib.util, collections
spec = importlib.util.spec_from_file_location("ms", sys.argv[0].replace("scen.py", "mapsearch_lib.py"))
ms = importlib.util.module_from_spec(spec); argv = list(sys.argv)
sys.argv = [argv[0], argv[1], argv[2]]; spec.loader.exec_module(ms); sys.argv = argv
from sm5a_emu import disasm
IPS = 16384  # instructions per second (32768 Hz / 2)
class Game(ms.Emu):
    def __init__(self, pmap):
        super().__init__(pmap); self.rows = [0, 0, 0]; self.frames = []; self.cur = []; self.frame_t = []; self.segs = []
    def kval(self):
        mux = ((~self.r) & 0xe) >> 1
        v = 0
        for i in range(3):
            if mux >> i & 1: v |= self.rows[i]
        return v
    def execute(self):
        op = self.op
        if op == 0x6a: self.k = self.kval()
        if op == 0x5d: self.cur.append(self.acc)
        super().execute()
        if op == 0x5c:
            self.frames.append(tuple(self.cur)); self.frame_t.append(self.n); self.cur = []
            self.segs.append((self.n, tuple(self.o), tuple(self.ox), self.bp))
    def step(self):
        if self.halt: self.ext_wakeup = self.kval() != 0
        return super().step()
BTN = {"time": (2, 1), "gameb": (2, 2), "gamea": (2, 4), "alarm": (2, 8), "rd": (1, 1), "ru": (1, 2), "ld": (1, 4), "lu": (1, 8)}
def run_script(pmap, script, verbose=False):
    g = Game(pmap)
    try:
        for t, action in script:
            target = int(t * IPS)
            while g.n < target: g.step()
            if action:
                row, bit = BTN[action.lstrip("+-")]
                if action.startswith("+"): g.rows[row] |= bit
                else: g.rows[row] &= ~bit
        return g, "OK"
    except Exception as x:
        return g, f"{type(x).__name__}: {x}"
if __name__ == "__main__":
    pm = [None] * 32
    for p, j in ms.FIXED.items(): pm[p] = j
    for kv in argv[3].split(","):
        if kv: p, j = kv.split(":"); pm[int(p)] = int(j)
    script = [(3, None), (3.0, "+gamea"), (3.3, "-gamea"), (8, None)]
    g, st = run_script(pm, script)
    print(st, "n", g.n, "ev", dict(g.ev))
    fr = g.frames
    print("frames", len(fr))
    for i in range(0, len(fr), max(1, len(fr) // 25)): print(f"  t={g.frame_t[i] / IPS:6.2f}s", "".join(f"{d:X}" for d in fr[i]))
