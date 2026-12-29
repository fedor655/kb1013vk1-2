# Game A/B with the joystick HELD at one position; print digit-frame changes and LCD bit activity
# usage: gametest.py bits tools mapfile END key joy [step]
import sys, importlib.util, collections
spec = importlib.util.spec_from_file_location("sc", sys.argv[0].replace("gametest.py", "scen.py"))
sc = importlib.util.module_from_spec(spec); argv = list(sys.argv)
sys.argv = [argv[0].replace("gametest.py", "scen.py"), argv[1], argv[2]]; spec.loader.exec_module(sc); sys.argv = argv
pm = [None] * 32
for p, j in sc.ms.FIXED.items(): pm[p] = j
for kv in open(argv[3]).read().strip().split(","): p, j = kv.split(":"); pm[int(p)] = int(j)
END = float(argv[4]); key = argv[5]; joy = argv[6]; STEP = float(argv[7]) if len(argv) > 7 else 0.05
script = [(1.0, "+" + key), (1.3, "-" + key)]
if joy != "none":
    for i, b in enumerate(joy.split("/")):
        script.append((2.0 + i * 0.001, "+" + b))
script.sort()
g = sc.Game(pm); si = 0; k = 0; lastfr = None; prevw = None
tog = collections.Counter(); onq = collections.Counter(); ns = 0; dig = []
try:
    while g.n < END * sc.IPS:
        tt = g.n / sc.IPS
        while si < len(script) and script[si][0] <= tt:
            a = script[si][1]; row, bit = sc.BTN[a[1:]]
            g.rows[row] = g.rows[row] | bit if a[0] == "+" else g.rows[row] & ~bit; si += 1
        target = int((k + 1) * STEP * sc.IPS)
        while g.n < target: g.step()
        k += 1
        fr = "".join(f"{d:X}" for d in g.frames[-1]) if g.frames else ""
        if fr != lastfr: dig.append((round(g.n / sc.IPS, 2), fr)); lastfr = fr
        w = tuple(g.o) + tuple(g.ox) + (g.bp & 1,)
        if prevw is not None:
            for i in range(18):
                d = w[i] ^ prevw[i]
                for bb in range(4):
                    if d >> bb & 1: tog[(i, bb)] += 1
        for i in range(18):
            for bb in range(4):
                if w[i] >> bb & 1: onq[(i, bb)] += 1
        ns += 1; prevw = w
except Exception as x:
    print("STOP", type(x).__name__, x)
print("t_end", round(g.n / sc.IPS, 1), "ev", dict(g.ev))
print("digit changes", len(dig))
for t, fr in dig[:60]: print(f"  t={t:6.2f} {fr}")
def nm(i, bb): return ("W" if i < 9 else "V") + str(i % 9) + "." + str(bb)
act = sorted(tog, key=lambda q: -tog[q])
print("toggling bits:", " ".join(f"{nm(*q)}:{tog[q]}/{100 * onq[q] // ns}%" for q in act))
print("always-on:", " ".join(nm(i, bb) for i in range(18) for bb in range(4) if onq[(i, bb)] == ns))
