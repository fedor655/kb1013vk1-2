# DFS over page maps with a scripted input scenario (Game class from scen.py)
import sys, copy, random, importlib.util, collections
spec = importlib.util.spec_from_file_location("sc", sys.argv[0].replace("mapsearch2.py", "scen.py"))
sc = importlib.util.module_from_spec(spec); argv = list(sys.argv); sys.argv = [argv[0].replace("mapsearch2.py", "scen.py"), argv[1], argv[2]]
spec.loader.exec_module(sc); sys.argv = argv
ms = sc.ms
END = float(argv[3]) if len(argv) > 3 else 20.0
MAXNODES = int(argv[4]) if len(argv) > 4 else 5000
random.seed(1)
script = [(4.0, "+gamea"), (4.3, "-gamea")]
t = 5.0; last = None
while t < END:
    b = random.choice(["lu", "ld", "ru", "rd"])
    if last: script.append((t, "-" + last))
    script.append((t + 0.01, "+" + b)); last = b; t += 0.6
script.sort()
def run(g):
    while g.n < END * sc.IPS:
        while g.si < len(script) and script[g.si][0] * sc.IPS <= g.n:
            a = script[g.si][1]; row, bit = sc.BTN[a[1:]]
            g.rows[row] = g.rows[row] | bit if a[0] == "+" else g.rows[row] & ~bit; g.si += 1
        g.step()
def cands(pmap, page):
    pool = ms.LEFT if page < 16 else ms.RIGHT
    used = set(v for v in pmap if v is not None)
    return [(s2, s1) for s2, s1 in pool if s2 not in used]
nodes = [0]; res = []
def dfs(g, path):
    nodes[0] += 1
    if nodes[0] > MAXNODES: return
    try:
        run(g); res.append((g.n, "OK", path, g)); return
    except ms.Fail as e:
        res.append((g.n, "FAIL " + str(e), path, g)); return
    except ms.Unmapped as u:
        page = u.args[0]
    for s2, s1 in cands(g.pmap, page):
        g2 = copy.deepcopy(g); k = page >> 1; g2.pmap[2 * k] = s2; g2.pmap[2 * k + 1] = s1
        dfs(g2, path + [f"{2*k}/{2*k+1}=j{s2}/j{s1}"])
pm = [None] * 32
for p, j in ms.FIXED.items(): pm[p] = j
g0 = sc.Game(pm); g0.si = 0
dfs(g0, [])
res.sort(key=lambda r: -r[0])
print("nodes", nodes[0], "leaves", len(res), " OK:", sum(1 for r in res if r[1] == "OK"))
for n, st, path, g in [r for r in res if r[1] == 'OK'][:20]:
    print(f"{n / sc.IPS:6.2f}s {st[:55]:55s} {' '.join(path)}")
    print("        ev:", {k: v for k, v in sorted(g.ev.items())}, " frames", len(g.frames), " last:", ["".join(f"{d:X}" for d in f) for f in g.frames[-3:]])
    for a, b in ((0, 4), (4, 8), (8, 12), (12, 16), (16, 20)):
        fs = [(o, ox) for n, o, ox, bp in g.segs if a * sc.IPS <= n < b * sc.IPS]
        d = sorted(set(fs), key=fs.index)
        print(f"          {a:2d}-{b:2d}s: frames {len(fs):5d} distinct {len(d):4d}  e.g. " + " ; ".join("".join(f"{v:X}" for v in o) + "/" + "".join(f"{v:X}" for v in ox) for o, ox in d[:3]))
