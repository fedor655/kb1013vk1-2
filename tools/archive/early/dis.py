# disassemble pages in LFSR order with coverage marks: dis.py tools rom_bits covdir pages...
import sys, json, glob
sys.path.insert(0, sys.argv[1])
from sm5a_emu import rom_from_bits, lfsr_next, disasm
rom = rom_from_bits(sys.argv[2]); cov = set()
for f in glob.glob(sys.argv[3] + "/*.json"): cov |= set(json.load(open(f))["cov"])
for p in map(int, sys.argv[4:]):
    pl = 0; out = []
    for i in range(63):
        a = p * 64 + pl; op = rom[a]; nx = lfsr_next(pl); txt = disasm(op)
        if op in (0x5e, 0x5f):
            prm = rom[p * 64 + nx]; txt = disasm(op, prm); nx2 = lfsr_next(nx)
            out.append(f"{'*' if a in cov else ' '}{p:2d}:{pl:02X} {op:02X} {prm:02X} {txt}"); pl = nx2; i += 1
        else:
            out.append(f"{'*' if a in cov else ' '}{p:2d}:{pl:02X} {op:02X}    {txt}"); pl = nx
        if pl == 0: break
    print(f"--- page {p}"); 
    for k in range(0, len(out), 3): print("   ".join(f"{x:24s}" for x in out[k:k + 3]))
