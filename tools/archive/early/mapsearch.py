# DFS over ROM page->column maps, driven by emulation from reset.
# usage: mapsearch.py bits tools [budget] [maxnodes]
import sys, copy, collections, numpy as np
sys.path.insert(0, sys.argv[2])
from sm5a_emu import SM5A, lfsr_next, disasm
b = np.load(sys.argv[1]).astype(np.int32)
BUDGET = int(sys.argv[3]) if len(sys.argv) > 3 else 300000
MAXNODES = int(sys.argv[4]) if len(sys.argv) > 4 else 3000
B = np.zeros((30, 64), np.int32)
for g in range(8): B[:, :63] |= (b[:, 30 * g:30 * g + 30].T << g)
PARAMS = {}
for j in range(30):
    ps = set(); pl = 0; i = 0
    while i < 63:
        op = int(B[j, pl]); nx = lfsr_next(pl)
        if op in (0x5e, 0x5f): ps.add(nx); nx = lfsr_next(nx); i += 2
        else: i += 1
        pl = nx
    PARAMS[j] = ps
# fixed part (a = 0: S2 chain = even page, S1 chain = odd page)
FIXED = {0: 1, 1: 0, 10: 10, 11: 11, 16: 28, 17: 29, 18: 27, 19: 26, 28: 21, 29: 21}
LEFT = [(2, 3), (5, 4), (6, 7), (9, 8), (13, 12), (14, 15)]       # (S2, S1) pairs, page pairs 1,2,3,4,6,7
RIGHT = [(18, 17), (19, 20), (23, 22), (24, 25)]        # page pairs 10..13
class Unmapped(Exception): pass
class Fail(Exception): pass
PROG = {0x58}   # TIS (CEND via 5E handled below)
class Emu(SM5A):
    def __init__(self, pmap):
        self.pmap = pmap; self.xfer = None; self.nsub = 0; self.noprog = 0; self.n = 0
        self.ev = collections.Counter(); self.pages = collections.Counter()
        super().__init__(bytes(0x740), trs_field=1)
    def col(self, page):
        if page >= 30: raise Fail(f"page {page} (dummy)")
        return self.pmap[page]
    def step(self):
        if self.halt:
            if self.ext_wakeup or self.gamma:
                self.halt = False; self.cb = 0; self.do_branch(0, 0, 0); self.xfer = "wake"; self.ev["wake"] += 1
            self.tick(2); return 2
        page = self.pc >> 6; j = self.col(page)
        if j is None: raise Unmapped(page)
        st = self.pc & 0x3f
        if self.xfer and st in PARAMS[j]: raise Fail(f"{self.xfer} into param p{page}(j{j}):{st:02X}")
        self.xfer = None
        self.prev_op, self.prev_pc = self.op, self.pc
        self.op = int(B[j, st]); self.increment_pc(); cyc = 1
        if self.op in (0x5e, 0x5f):
            self.param = int(B[j, self.pc & 0x3f]); self.increment_pc(); cyc = 2
        if self.skip:
            self.skip = False; self.op = 0
        else:
            op = self.op
            if self.trace: self.trace(self.prev_pc, op)
            if op in (0x6e, 0x6f) and not self.rsub: raise Fail(f"RTN outside sub at p{page}(j{j}):{st:02X}")
            if op == 0x5e and self.param not in (0, 4): raise Fail(f"illegal 5E {self.param:02X} at p{page}(j{j}):{st:02X}")
            if op >= 0x80 or op in (0x6e, 0x6f): self.xfer = disasm(op)
            if op in PROG or (op == 0x5e and self.param == 0): self.noprog = 0
            if op in (0x58, 0x6a, 0x5c, 0x5d, 0x5e, 0x03): self.ev[disasm(op, self.param)] += 1
            if op == 0x58 or op == 0x6a: pass
            self.execute()
            if op == 0x5e and self.param == 0: self.ev["CEND"] += 1
        self.n += 1; self.noprog += 1; self.pages[page] += 1
        self.nsub = self.nsub + 1 if self.rsub else 0
        if self.nsub > 4000: raise Fail(f"stuck in sub at p{page}(j{j})")
        if self.noprog > 60000: raise Fail(f"no TIS/CEND near p{page}(j{j})")
        self.tick(2 * cyc); return 2 * cyc
def candidates(pmap, page):
    k = page >> 1
    pool = LEFT if page < 16 else RIGHT
    used = set(v for v in pmap if v is not None)
    return [(s2, s1) for s2, s1 in pool if s2 not in used]
nodes = [0]; results = []
def dfs(emu, depth, path):
    nodes[0] += 1
    if nodes[0] > MAXNODES: return
    try:
        while emu.n < BUDGET: emu.step()
        results.append((emu.n, dict(emu.ev), path, list(emu.pmap), "OK")); return
    except Fail as e:
        results.append((emu.n, dict(emu.ev), path, list(emu.pmap), "FAIL " + str(e))); return
    except Unmapped as u:
        page = u.args[0]
    for s2, s1 in candidates(emu.pmap, page):
        e2 = copy.deepcopy(emu); k = page >> 1
        e2.pmap[2 * k] = s2; e2.pmap[2 * k + 1] = s1
        dfs(e2, depth + 1, path + [f"{2*k}/{2*k+1}=j{s2}/j{s1}"])
pmap = [None] * 32
for p, j in FIXED.items(): pmap[p] = j
dfs(Emu(pmap), 0, [])
results.sort(key=lambda r: -r[0])
print("nodes", nodes[0], "leaves", len(results))
for n, ev, path, pm, st in results[:25]:
    print(f"{n:7d} {st[:60]:60s} {' '.join(path)}")
    print("        ev:", {k: v for k, v in sorted(ev.items())})
