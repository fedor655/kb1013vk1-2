# replay segrec_inf run (same seed) and print display-RAM nibble changes between t1 and t2
import sys, random, importlib.util
spec = importlib.util.spec_from_file_location("nr", sys.argv[1] + "/nupogodi_run.py"); nr = importlib.util.module_from_spec(spec); spec.loader.exec_module(nr)
sys.path.insert(0, sys.argv[1])
from sm5a_emu import rom_from_bits
HZ = 32768
c = nr.Handheld(rom_from_bits(sys.argv[2])); random.seed(int(sys.argv[3])); key = sys.argv[4]; T1, T2 = float(sys.argv[5]), float(sys.argv[6])
POS = ["rd", "ru", "ld", "lu"]; pos = 0; nextmove = 2.0; nxt = 32; wend = int(0.05 * HZ)
WATCH = [0x04, 0x08, 0x09, 0x0a, 0x0b, 0x0c, 0x14, 0x18, 0x19, 0x1a, 0x1b, 0x1c]
c.press("+" + key); prev = None; last_pc_w = {}
class Hook: pass
orig_ram_w = c.ram_w
def ram_w(v, _c=c):
    a = _c.ram_addr(_c.bm, _c.bl)
    if a in WATCH and T1 <= _c.ticks / HZ <= T2 and (_c.ram[a] & 0xf) != (v & 0xf):
        print(f"  t={_c.ticks / HZ:6.3f} pc={_c.prev_pc >> 6:2d}:{_c.prev_pc & 63:02X} op={_c.op:02X} RAM[{a:02X}] {_c.ram[a]:X}->{v & 0xf:X}")
    orig_ram_w(v)
c.ram_w = ram_w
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
