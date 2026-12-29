"""romfetch.py <netlist> [n=3000] [all=0] [predata=1]: ROM read path on the switch level, driven from a real run.

The behavioural SM5A (tools/sm5a_emu.py) runs the game; every ROM fetch address pc is replayed on the extracted
netlist (sub-circuit of the read path):
  page register outputs  = select lines ROM_L<k>t (rows 9, 12, 15, 18, 6 of the right column) := page bit k
  PL register outputs    = OUT of rows 23, 26, .., 38 (decoder 'left' lines)            := NOT PL bit k
  precharge   1150 = 1 (word lines low, decoder disabled, decoder complements computed), ROM_EVAL = 0
  decode      1150 = 0 with the roots and data lines driven 1 (their real precharge path is not resolved yet),
              then released
  evaluate    ROM_EVAL = 1;  root g = data bit g
Compared with the rom byte of sm5a_emu at pc (all 8 bits)."""
import sys, os, json, collections
P = r"D:/kb1013vk1-2"
sys.path.insert(0, os.path.join(P, "tools"))
import swsim2
from sm5a_emu import SM5A, rom_from_bits

a = sys.argv[1:]
opt = dict(x.split("=", 1) for x in a[1:] if "=" in x)
nl = json.load(open(a[0]))
T = nl["transistors"]
names = {v["name"]: int(k) for k, v in nl["nets"].items() if v.get("name")}
WL = [names[f"ROM_WL{r}"] for r in range(63)]
SELT = [names[f"ROM_L{k}t"] for k in range(1, 6)]
SEL = [names[f"ROM_L{k}{s}"] for k in range(1, 6) for s in "tc"]
ROOT = [names.get(f"ROM_ROOT{g}") for g in range(8)]
EVAL = names["ROM_EVAL"]
pp = [t for t in T if t["type"] == "p" and ROOT[1] in (t["s"], t["d"])]
CLK = collections.Counter(t["g"] for t in pp).most_common(1)[0][0]           # 1150: PRE_WL = EN = root pass
# data lines: the far side of the root pass p's (gate 1150); precharged with the roots (path not resolved yet)
DATA = sorted({(t["d"] if t["s"] in ROOT else t["s"]) for t in T if t["type"] == "p" and t["g"] == CLK
               and (t["s"] in ROOT or t["d"] in ROOT)})
PRE_NODES = [n for n in ROOT if n is not None] + (DATA if opt.get("predata", "1") == "1" else [])
def out_of_row(y):
    for t in T:
        if t["type"] == "p" and 8630 <= t["x"] < 8650 and abs(t["y"] - y) < 6:
            o = [n for n in (t["s"], t["d"]) if sum(1 for u in T if n in (u["s"], u["d"])) < 20]
            if len(o) == 1: return o[0]
    return None
PLOUT = [out_of_row(1549 + 62.57 * (20 + 3 * k)) for k in range(6)]
PGOUT = [out_of_row(1549 + 62.57 * (r - 3)) for r in (6, 9, 12, 15, 18)]
print("data lines", DATA); print("1150 =", CLK, " PL OUT", PLOUT, " page OUT", PGOUT, " select t", SELT)
assert PGOUT == [SELT[4], SELT[0], SELT[1], SELT[2], SELT[3]], "page register rows are not the select lines"
dec_gates = collections.Counter(t["g"] for t in T if t["type"] == "p" and 6780 <= t["x"] <= 7060 and 5030 <= t["y"] <= 6500)
print("PL OUT nets used as decoder gates:", [dec_gates.get(n, 0) for n in PLOUT])
inrom = lambda t: 2300 <= t["x"] <= 7200 and 4600 <= t["y"] <= 6700
gset = set(WL) | set(SEL) | {EVAL} | set(PLOUT)
# decoder lines: the gates of the decoder p's plus the complement lines driven by the inverters under it
gset |= set(dec_gates)
keep = [t for t in T if (t["g"] in gset and inrom(t)) or (t["g"] == CLK and inrom(t))]
sub = dict(nl, transistors=keep)
VDDS = [int(k) for k, v in nl["nets"].items() if v.get("name") == "VDD"]
VSSS = [int(k) for k, v in nl["nets"].items() if v.get("name") == "VSS"]
c = swsim2.Chip(sub, vdd=VDDS, gnd=VSSS)
print(f"model: {len(keep)} transistors")

def read(pc):
    page, pl = pc >> 6, pc & 0x3f
    for k in range(5): c.drive(SELT[k], (page >> k) & 1)
    for k in range(6): c.drive(PLOUT[k], 1 - ((pl >> k) & 1))
    c.drive(CLK, 1); c.drive(EVAL, 0); c.settle(50000)          # precharge: word lines low, decoder off
    for n in PRE_NODES: c.drive(n, 1)
    c.drive(CLK, 0); c.settle(50000)                            # decode, roots (and data lines) held high
    for n in PRE_NODES: c.drive(n, None)
    c.settle(50000)
    c.drive(EVAL, 1); ok = c.settle(50000)                      # evaluate
    return [c.get(n) if n is not None else None for n in ROOT], ok

rom = rom_from_bits(os.path.join(P, "chip", "rom", "rom_bits.npy"))
fetches = []
class Rec(SM5A):
    def rom_r(self, pc):
        fetches.append(pc & 0x7ff)
        return super().rom_r(pc)
cpu = Rec(rom); cpu.reset()
N = int(opt.get("n", 3000))
while len(fetches) < N: cpu.step()
fetches = fetches[:N]
uniq = sorted(set(fetches))
if opt.get("all", "0") == "1": uniq = [pg << 6 | r for pg in range(29) for r in range(63)]
print(f"{N} fetches, {len(uniq)} distinct addresses, pages {sorted(set(p >> 6 for p in uniq))}")
good = bad = xs = 0; badl = []; unset = 0
cache = {}
for pc in uniq:
    eff = pc if pc < 0x700 else 0x700 | (pc & 0x3f)
    got, ok = read(eff); unset += not ok
    want = rom[eff]
    for g in range(8):
        v = got[g]
        if v not in (0, 1): xs += 1; continue
        if v == (want >> g) & 1: good += 1
        else:
            bad += 1
            if len(badl) < 20: badl.append((hex(pc), g, v, (want >> g) & 1))
    cache[pc] = got
print(f"bits 0..7 of the distinct fetches: {good} ok, {bad} wrong, {xs} X; unsettled reads {unset}")
if badl: print("first mismatches (pc, bit, got, want):", badl)
