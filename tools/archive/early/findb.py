# find places that point B at a RAM address (LB / LBL) and show the next instructions
import sys, json, glob
sys.path.insert(0, sys.argv[1])
from sm5a_emu import rom_from_bits, lfsr_next, disasm, SM5A
rom = rom_from_bits(sys.argv[2]); cov = set()
for f in glob.glob(sys.argv[3] + "/*.json"): cov |= set(json.load(open(f))["cov"])
want = int(sys.argv[4], 16)
def addr_of(op, prm):
    if (op & 0xf0) == 0x40: bm = op & 3; bl = (op >> 2 & 3) | (8 if (op & 0xc) else 0); return SM5A.ram_addr(bm, bl)
    if op == 0x5f: return SM5A.ram_addr((prm & 0x7f) >> 4, prm & 0xf)
for p in range(29):
    seq = []; pl = 0
    for i in range(63):
        op = rom[p * 64 + pl]; n = lfsr_next(pl); prm = None
        if op in (0x5e, 0x5f): prm = rom[p * 64 + n]; n = lfsr_next(n)
        seq.append((pl, op, prm)); pl = n
        if pl == 0: break
    for k, (pl, op, prm) in enumerate(seq):
        a = addr_of(op, prm)
        if a == want:
            nxt = " ; ".join(f"{'*' if p * 64 + q in cov else ''}{disasm(o, r)}" for q, o, r in seq[k + 1:k + 6])
            print(f"{'*' if p * 64 + pl in cov else ' '}p{p}:{pl:02X} {disasm(op, prm)} -> {nxt}")
