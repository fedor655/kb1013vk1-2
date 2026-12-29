"""romtest.py <netlist> [n=300] [full=0] [seed=1] [all=0] [hold=NET:V,..] [pol=n]
Switch-level read of the ROM core of the extracted netlist, compared with chip/rom/rom_bits.npy.

Core only (full=0): the netlist is cut down to the transistors gated by the template nets ROM_WL<r> (chain keys)
and ROM_L* (column-tree keys).  full=1 keeps the whole chip (other drivers on the nodes can interfere).
One read (page p, row r):
  1. discharge: all word lines and select lines 0 (every key on), ROM_BOT<g> = 0 -> all ROM nodes 0
  2. address: select lines of page p (true L<k>t = not bit k, complement L<k>c = bit k: p keys conduct on 0),
     word line r = 1 (its keys off), all other word lines 0
  3. evaluate: ROM_BOT<g> = 1; ROM_ROOT<g> = 1 iff chain 30g + j(p) conducts, i.e. no key on row r
Expected bit (emulator convention, sm5a_emu.rom_from_bits): byte bit g = rom_bits[r, 30g + j(p)];
the report gives the agreement for root = 1 - bit and for root = bit.
all=1: every (page, row) of the ROM (29 x 63 reads).
pol=n (ram45+: n-channel array and tree, bottom template with ROM_EVAL): one read is
  1. precharge: word lines decoded (selected 0, others 1), select lines of page p (L<k>t = bit k, L<k>c = not bit k),
     ROM_EVAL = 0 (bottom rails charged by the p keys), roots driven 1
  2. evaluate: roots released, ROM_EVAL = 1 (bottoms grounded); root = 1 iff the chain has a key on row r (bit = 1)."""
import sys, os, json, random, collections
P = r"D:/kb1013vk1-2"
sys.path.insert(0, os.path.join(P, "tools"))
import numpy as np
import swsim2
from sm5a_emu import PAGE_OF_COLUMN

a = sys.argv[1:]
opt = dict(x.split("=", 1) for x in a[1:] if "=" in x)
nl = json.load(open(a[0]))
names = {v["name"]: int(k) for k, v in nl["nets"].items() if v.get("name")}
WL = [names[f"ROM_WL{r}"] for r in range(63)]
LINES = [f"L{k}{s}" for k in range(1, 6) for s in "tc"]
SEL = {ln: names[f"ROM_{ln}"] for ln in LINES}
ROOT = [names.get(f"ROM_ROOT{g}") for g in range(8)]
BOT = [names[f"ROM_BOT{g}"] for g in range(8)]
full = opt.get("full", "0") == "1"
pol = opt.get("pol", "n")
EVAL = names.get("ROM_EVAL")
if not full:
    keep = set(WL) | set(SEL.values()) | ({EVAL} if EVAL is not None else set())
    nl = dict(nl, transistors=[t for t in nl["transistors"] if t["g"] in keep])
print(f"transistors in the model: {len(nl['transistors'])}")
VDDS = [int(k) for k, v in nl["nets"].items() if v.get("name") == "VDD"]
VSSS = [int(k) for k, v in nl["nets"].items() if v.get("name") == "VSS"]
c = swsim2.Chip(nl, vdd=VDDS, gnd=VSSS)
for kv in filter(None, opt.get("hold", "").split(",")):
    n, v = kv.split(":"); c.drive(int(n), int(v))
bits = np.load(os.path.join(P, "chip", "rom", "rom_bits.npy")).astype(int)
col_of_page = {p: j for j, p in PAGE_OF_COLUMN.items()}

def read_n(page, r):
    for k in range(5):
        b = (page >> k) & 1
        c.drive(SEL[f"L{k + 1}t"], b); c.drive(SEL[f"L{k + 1}c"], 1 - b)
    for i, n in enumerate(WL): c.drive(n, 0 if i == r else 1)
    c.drive(EVAL, 0)
    for n in ROOT:
        if n is not None: c.drive(n, 1)
    c.settle(50000)
    for n in ROOT:
        if n is not None: c.drive(n, None)
    c.settle(50000)
    c.drive(EVAL, 1)
    ok = c.settle(50000)
    return [c.get(n) if n is not None else None for n in ROOT], ok

def read(page, r):
    for n in SEL.values(): c.drive(n, 0)
    for n in WL: c.drive(n, 0)
    for n in BOT: c.drive(n, 0)
    c.settle(50000)
    for k in range(5):
        b = (page >> k) & 1
        c.drive(SEL[f"L{k + 1}t"], 1 - b); c.drive(SEL[f"L{k + 1}c"], b)
    c.drive(WL[r], 1)
    c.settle(50000)
    for n in BOT: c.drive(n, 1)
    ok = c.settle(50000)
    return [c.get(n) if n is not None else None for n in ROOT], ok

if opt.get("all", "0") == "1":
    todo = [(p, r) for p in range(29) for r in range(63)]
else:
    rnd = random.Random(int(opt.get("seed", 1)))
    todo = [(rnd.randrange(29), rnd.randrange(63)) for _ in range(int(opt.get("n", 300)))]
agree = collections.Counter(); per_g = collections.defaultdict(collections.Counter); bad = []
xs = 0; unsettled = 0
for page, r in todo:
    got, ok = (read_n if pol == "n" else read)(page, r)
    unsettled += not ok
    j = col_of_page[page]
    for g in range(8):
        v = got[g]; e = bits[r, 30 * g + j]
        if v not in (0, 1): xs += 1; per_g[g]["x"] += 1; continue
        agree["inv"] += v == 1 - e; agree["dir"] += v == e; agree["n"] += 1
        want = e if pol == "n" else 1 - e
        per_g[g]["ok" if v == want else "bad"] += 1
        if v != want and len(bad) < 30: bad.append((page, r, g, v, int(e)))
print(f"reads {len(todo)}, root samples {agree['n']} (+{xs} X), unsettled reads {unsettled}")
print(f"agreement root = 1 - bit: {agree['inv']}/{agree['n']}   root = bit: {agree['dir']}/{agree['n']}")
for g in range(8): print(f"  group {g}: {dict(per_g[g])}")
if bad: print("first mismatches (page, row, group, root, bit):", bad[:30])
