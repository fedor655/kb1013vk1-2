# longer play scenario: Game A, random joystick; print digit frames when they change
import sys, random, importlib.util
spec = importlib.util.spec_from_file_location("sc", sys.argv[0].replace("play.py", "scen.py"))
sc = importlib.util.module_from_spec(spec); argv = list(sys.argv)
sys.argv = [argv[0].replace("play.py", "scen.py"), argv[1], argv[2]]; spec.loader.exec_module(sc); sys.argv = argv
pm = [None] * 32
for p, j in sc.ms.FIXED.items(): pm[p] = j
for kv in open(argv[3]).read().strip().split(","): p, j = kv.split(":"); pm[int(p)] = int(j)
END = float(argv[4]); key = argv[5] if len(argv) > 5 else "gamea"; seed = int(argv[6]) if len(argv) > 6 else 1
random.seed(seed)
script = [(2.0, "+" + key), (2.3, "-" + key)]
t, last = 3.0, None
while t < END:
    b = random.choice(["lu", "ld", "ru", "rd"])
    if last: script.append((t, "-" + last))
    script.append((t + 0.01, "+" + b)); last = b; t += random.choice([0.3, 0.5, 0.8, 1.2])
script.sort()
g, st = sc.run_script(pm, script + [(END, None)])
print(st, "n", g.n, "ev", dict(g.ev))
prev = None
for i, f in enumerate(g.frames):
    s = "".join(f"{d:X}" for d in f) + " W=" + "".join(f"{v:X}" for v in g.segs[i][1]) + " W2=" + "".join(f"{v:X}" for v in g.segs[i][2]) + " bp=%X" % g.segs[i][3]
    if s != prev and i < 400: print(f"  t={g.frame_t[i] / sc.IPS:6.2f}s #{i} {s}")
    prev = s
print("frames", len(g.frames))
