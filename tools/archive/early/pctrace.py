# replay seed run; print executed instruction trace in a time window (compact)
import sys, random, importlib.util
spec = importlib.util.spec_from_file_location("nr", sys.argv[1] + "/nupogodi_run.py"); nr = importlib.util.module_from_spec(spec); spec.loader.exec_module(nr)
sys.path.insert(0, sys.argv[1])
from sm5a_emu import rom_from_bits, disasm
HZ = 32768
c = nr.Handheld(rom_from_bits(sys.argv[2])); random.seed(int(sys.argv[3])); key = sys.argv[4]; T1, T2 = float(sys.argv[5]), float(sys.argv[6])
POS = ["rd", "ru", "ld", "lu"]; pos = 0; nextmove = 2.0; nxt = 32; wend = int(0.05 * HZ); out = []
def tr(pc, op):
    t = c.ticks / HZ
    if T1 <= t <= T2:
        a = c.ram_addr(c.bm, c.bl)
        out.append(f"{pc >> 6:2d}:{pc & 63:02X} {disasm(op, c.rom_r((pc & ~63) | ((pc & 63) >> 1 | (0 if ((pc >> 1 ^ pc) & 1) else 0x20))) if op in (0x5e, 0x5f) else None):9s} A={c.acc:X} B={a:02X} M={c.ram[a]:X} C={c.c}{' s' if c.rsub else ''}")
c.trace = tr
c.press("+" + key)
while c.ticks < T2 * HZ:
    t = c.ticks / HZ
    if t > 1.3 and c.rows[2]: c.rows[2] = 0
    if t >= nextmove:
        pos = random.randrange(4); c.rows[1] = {"rd": 1, "ru": 2, "ld": 4, "lu": 8}[POS[pos]]; nextmove += random.choice([0.5, 1.0, 2.0])
    c.step()
    while c.ticks >= nxt:
        nxt += 32
        if nxt >= wend:
            wend += int(0.05 * HZ)
            if c.ram[0x2a] > 2 and c.ram[0x2a] < 8: c.ram[0x2a] = 2
print(f"{len(out)} instructions"); print("\n".join(out))
