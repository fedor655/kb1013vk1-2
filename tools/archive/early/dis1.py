# one instruction per line, LFSR order, with coverage mark and the 16:xx jump-table meaning of TRS targets
import sys, json, glob
sys.path.insert(0, sys.argv[1])
from sm5a_emu import rom_from_bits, lfsr_next, disasm
rom = rom_from_bits(sys.argv[2]); cov = set()
for f in glob.glob(sys.argv[3] + "/*.json"): cov |= set(json.load(open(f))["cov"])
def tgt16(x):   # TRS x from main -> 16:x ; if 16:x is itself TRS y -> block jump
    op = rom[16 * 64 + x]
    if op >= 0xc0:
        y = op & 0x3f; return f"16:{x:02X}->{16 | (y >> 4 & 3)}:{y & 15:02X}"
    return f"16:{x:02X}"
for p in map(int, sys.argv[4:]):
    pl = 0; print(f"--- page {p}")
    for i in range(63):
        a = p * 64 + pl; op = rom[a]; nx = lfsr_next(pl); prm = None
        if op in (0x5e, 0x5f): prm = rom[p * 64 + nx]; nx = lfsr_next(nx)
        extra = f"   ; {tgt16(op & 0x3f)}" if op >= 0xc0 else ""
        print(f"{'*' if a in cov else ' '} {p:2d}:{pl:02X}  {disasm(op, prm)}{extra}")
        pl = nx
        if pl == 0: break
