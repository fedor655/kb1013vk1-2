# sample full LCD state (W, W', BP) every 0.1 s during a scripted run; print changes
import sys, random, importlib.util
spec = importlib.util.spec_from_file_location("sc", sys.argv[0].replace("lcdtrace.py", "scen.py"))
sc = importlib.util.module_from_spec(spec); argv = list(sys.argv)
sys.argv = [argv[0].replace("lcdtrace.py", "scen.py"), argv[1], argv[2]]; spec.loader.exec_module(sc); sys.argv = argv
pm = [None] * 32
for p, j in sc.ms.FIXED.items(): pm[p] = j
for kv in open(argv[3]).read().strip().split(","): p, j = kv.split(":"); pm[int(p)] = int(j)
END = float(argv[4]); key = argv[5]; seed = int(argv[6]); joy = argv[7] if len(argv) > 7 else "rand"
random.seed(seed)
script = [(1.0, "+" + key), (1.3, "-" + key)] if key != "none" else []
t, last = 2.0, None
while joy != "none" and t < END:
    b = random.choice(["lu", "ld", "ru", "rd"]) if joy == "rand" else joy
    if last: script.append((t, "-" + last))
    script.append((t + 0.01, "+" + b)); last = b; t += 0.7
script.sort()
g = sc.Game(pm); si = 0; prev = None; out = []
try:
    k = 0
    while g.n < END * sc.IPS:
        tt = g.n / sc.IPS
        while si < len(script) and script[si][0] <= tt:
            a = script[si][1]; row, bit = sc.BTN[a[1:]]
            if a[0] == "+": g.rows[row] |= bit
            else: g.rows[row] &= ~bit
            si += 1
        target = min(END * sc.IPS, (k + 1) * sc.IPS // 10)
        while g.n < target: g.step()
        k += 1
        st = "".join(f"{v:X}" for v in g.o) + " " + "".join(f"{v:X}" for v in g.ox) + f" bp{g.bp:X}"
        if st != prev: out.append(f"t={g.n / sc.IPS:6.1f} {st}  rows={g.rows}")
        prev = st
except Exception as x:
    out.append(f"STOP {type(x).__name__}: {x}")
print("\n".join(out[:120])); print("changes", len(out), "n", g.n, "ev", dict(g.ev))
