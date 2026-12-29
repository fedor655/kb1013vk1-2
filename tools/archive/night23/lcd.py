"""lcd.py nl boot|load.pkl cycles [keys] [every=n] [save=f] : both display registers of the chip bit by bit, and the picture as the LCD glass sees it (voltages of the 36 segment pads against H1 / H2), compared with the reference"""
import sys; sys.path.insert(0, "../t"); from cosim import *
opt = dict(a.split("=", 1) for a in sys.argv[5:]); c = Co(sys.argv[1]); c.start("../out/stk.npz") if sys.argv[2] == "boot" else c.load(sys.argv[2]); N = int(sys.argv[3]); KEY = collections.defaultdict(str); [KEY.__setitem__(int(a.split(":")[0]), a.split(":")[1]) for a in sys.argv[4].split("/") if ":" in a]
if sys.argv[4].startswith("random"):                         # random,seed,from,to : a seeded player: every now and then one of the eight buttons for a while
    import random
    _, seed, fr, to = sys.argv[4].split(","); rnd = random.Random(int(seed)); t = int(fr)
    while t < int(to):
        b = rnd.choices(["ru", "rd", "lu", "ld", "gamea", "gameb", "time", "alarm"], [10, 10, 10, 10, 2, 2, 1, 1])[0]; d = rnd.randint(1500, 9000); KEY[t] = "+" + b; KEY[t + d] = "-" + b; t += d + rnd.randint(200, 9000)
rambad = ramchk = sleeps = 0; s, r = c.s, c.r; g = s.c.get
at = lambda v: s.dev(v[1], v[2], v[0])[v[3]]
W1 = {k: at(v) for k, v in json.load(open("../out/wprime.json")).items()}; W0 = {k: at(v) for k, v in json.load(open("../out/wout.json")).items() if v}; PM = json.load(open("../out/padmap.json")); PAD = {}
for k, (p, n) in PM.items():
    p, n = s.dev(*map(float, p.split(",")), "p"), s.dev(*n, "n"); com = {p["s"], p["d"]} & {n["s"], n["d"]}; assert len(com) == 1, k; PAD[k] = com.pop()
A, B, C, D = (s.dev(*q)["g"] for q in ((6468, 7051), (6789, 6874.5), (7320, 7038), (7625, 6942)))          # A = 0: H1 at the supply, B = 0: H1 at ground, both 1: middle level; C, D the same for H2
def common(p, n): p, n = s.dev(*p, "p"), s.dev(*n, "n"); return ({p["s"], p["d"]} & {n["s"], n["d"]}).pop()
RP = [s.dev(9229.5, 6584.5, "n")["g"], common((5705, 6748), (5726, 6857)), common((5326.5, 6727), (5341, 6848)), common((4948.5, 6703), (4948, 6820))]      # R1: gate of the open-drain key (sound), R2-R4: push-pull pads = the inverted bits
badr = 0; rtog = [0] * 4; rl = None
lev = lambda a, b: "+" if not g(a) else "-" if not g(b) else "0"
bad1 = bad0 = seen = 0; first = {}; hs = collections.Counter(); lit = {}; last = None; frames = pics = wrongpics = 0; seq = []
ref_hist = collections.deque(maxlen=6); rr = collections.deque(maxlen=6); pic0 = None; stable = 0; worst = collections.Counter()
for i in range(N):
    ok = c.cyc(KEY.get(i, ''))
    if not ok: print(f'DIFFERENCE of the program at step {c.step()} (cycle {i}): chip {c.s.addr():03X}:{c.s.ir():02X} reference {fold(r.seq[c.pos]):03X}'); break
    if i % 50000 == 49999: print(i + 1, 'cycles, asleep', sleeps, 'memory checks', ramchk, 'wrong', rambad, f'{time.time() - c.t0:.0f} s, W-', bad1, 'W', bad0, 'R', badr, 'pictures', pics, 'wrong', wrongpics, 'W', ''.join(f'{x:X}' for x in r.o), 'W-', ''.join(f'{x:X}' for x in r.ox), flush=True)
    w1 = {k: g(n) for k, n in W1.items()}; ref_hist.append((tuple(r.ox), tuple(r.o), r.bp & 1)); rr.append(r.r); rv = sum(g(n) << b for b, n in enumerate(RP)) ^ 14
    if all(rv != q for q in rr): badr += 1; first.setdefault('R', (c.step(), rv, list(rr)))
    if rl is not None: rtog = [a + ((rv ^ rl) >> b & 1) for b, a in enumerate(rtog)]
    rl = rv
    if getattr(c, "sleep", 0):
        sleeps += 1
        if sleeps % 1000 == 0:
            ramchk += 1; m = c.ram(); w = {f"{d >> 4}.{d & 15:X}": (v, r.ram[d]) for d, v in m.items() if v != r.ram[d]}
            if w: rambad += 1; first.setdefault("RAM", (i, w))
    e1 = min(sum(w1[k] != (h[0][int(k[0])] >> int(k[2]) & 1) for k in w1) for h in ref_hist); e0 = min(sum(g(n) != (h[1][int(k[0])] >> int(k[2]) & 1) for k, n in W0.items()) for h in ref_hist)
    if e1: bad1 += 1; first.setdefault("W'", (c.step(), e1))
    if e0: bad0 += 1; first.setdefault("W", (c.step(), e0, [(k, g(n), w) for k, n in W0.items() for w in [ref_hist[-1][1][int(k[0])] >> int(k[2]) & 1] if g(n) != w][:6]))
    h1, h2 = lev(A, B), lev(C, D); hs[h1 + h2] += 1
    if (h1, h2) != last: seq.append((i, h1 + h2)); last = (h1, h2)
    st = ref_hist[-1]; stable = stable + 1 if len(set(ref_hist)) == 1 and st == pic0 else 0; pic0 = st
    for k, n in PAD.items():
        v = "+" if g(n) else "-"
        for row, h in ((0, h1), (1, h2)):
            if h != "0": lit.setdefault((row, k), collections.Counter())[h != v] += 1
    if stable and stable % 600 == 0:           # a still picture for more than a whole LCD frame: compare it
        pics += 1; bad = []
        for (row, k), q in lit.items():
            on = q[True] > q[False]; want = (st[1] if row == 0 else st[0])[int(k[0])] >> int(k[2]) & 1 if st[2] else 0
            if on != bool(want) or min(q.values() if len(q) == 2 else [0]) > .1 * sum(q.values()): bad.append((f"H{row + 1}.o{k}", dict(q), want))
        wrongpics += bool(bad)
        for b in bad: worst[b[0]] += 1
        if bad and wrongpics <= 3: print(f"cycle {i}: {len(bad)} of {len(lit)} segments differ", bad[:6])
        lit = {}
    if not stable: lit = {}
print("cycles", i + 1, "asleep", sleeps, "memory checked", ramchk, "wrong", rambad, "keys", len(KEY) // 2, "wakes", getattr(c, "woke", None), "| W' wrong in", bad1, "cycles, W wrong in", bad0, first, "| R wrong in", badr, "toggles of R1-R4", rtog, "| levels H1H2", dict(hs), "| first changes", seq[:10]); print("still pictures compared", pics, "wrong", wrongpics, worst.most_common(12))
if "save" in opt: c.save(opt["save"])
