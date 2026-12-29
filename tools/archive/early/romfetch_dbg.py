import sys, runpy
sys.argv = [sys.argv[0], sys.argv[1], "n=10"]
g = runpy.run_path(r"D:/kb1013-work/dbg/romfetch.py")
c, read, WL, SEL, ROOT, rom = g["c"], g["read"], g["WL"], g["SEL"], g["ROOT"], g["rom"]
for pc in (0x29a, 0x2a2, 0x390, 0x3c5):
    got, ok = read(pc)
    wl = [c.get(n) for n in WL]
    low = [r for r, v in enumerate(wl) if v == 0]; xs = [r for r, v in enumerate(wl) if v not in (0, 1)]
    print(hex(pc), "PL", hex(pc & 0x3f), "page", pc >> 6, "WL low", low[:8], "X", xs[:8], "sel", [c.get(n) for n in SEL],
          "roots", got, "want", [(rom[pc] >> b) & 1 for b in range(8)])
