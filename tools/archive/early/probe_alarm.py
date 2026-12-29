# probe: alarm keys / mode RAM 39, 3A and the corner segments; miss icons vs forced RAM 2A
import sys, importlib.util, numpy as np
spec = importlib.util.spec_from_file_location("nr", sys.argv[1] + "/nupogodi_run.py"); nr = importlib.util.module_from_spec(spec); spec.loader.exec_module(nr)
sys.path.insert(0, sys.argv[1])
from sm5a_emu import rom_from_bits
HZ = 32768
ROM = rom_from_bits(sys.argv[2])
NAMES = {}
for o in range(9):
    for b in range(4):
        NAMES[(o * 2) * 4 + b] = f"H1.o{o}.{b}"; NAMES[(o * 2 + 1) * 4 + b] = f"H2.o{o}.{b}"
def segs(c):
    v = np.zeros(72)
    if c.bp & 1:
        for o in range(9):
            for b in range(4):
                v[(o * 2) * 4 + b] = c.o[o] >> b & 1; v[(o * 2 + 1) * 4 + b] = c.ox[o] >> b & 1
    return v
def run(c, until, force=None, win=0.05):
    """step to time `until`, return list of (t, visible-vector) per window"""
    out = []; acc = np.zeros(72); ns = 0; nxt = (c.ticks // 32 + 1) * 32; wend = c.ticks + int(win * HZ)
    while c.ticks < until * HZ:
        if force: force(c)
        if c.halt and not c.gamma and c.kval() == 0:
            n = max(1, min(0x8000 - c.div, wend - c.ticks))
            k = 0
            while nxt <= c.ticks + n: k += 1; nxt += 32
            if k: acc += segs(c) * k; ns += k
            c.div = (c.div + n) & 0x7fff; c.ticks += n
            if c.div == 0: c.gamma = 1
        else:
            c.step()
            while c.ticks >= nxt: acc += segs(c); ns += 1; nxt += 32
        if c.ticks >= wend:
            out.append((c.ticks / HZ, (acc / max(ns, 1) > 0.5))); acc[:] = 0; ns = 0; wend += int(win * HZ)
    return out
def digits(v):
    return "".join("#" if v[(o * 2) * 4 + 1] else "." for o in (5, 6, 7))
WATCH = ["H2.o4.0", "H2.o4.1", "H2.o4.2", "H2.o4.3", "H1.o4.0", "H1.o4.1", "H1.o4.2", "H1.o4.3", "H2.o6.0", "H2.o5.0", "H1.o1.2"]
WI = [k for n in WATCH for k, v in NAMES.items() if v == n]
def show(c, tag, wins):
    m = np.mean([w for _, w in wins], axis=0) if wins else np.zeros(72)
    print(f"{tag:28s} t={c.ticks / HZ:7.2f} [39]={c.ram[0x39]:X} [3A]={c.ram[0x3a]:X} [2A]={c.ram[0x2a]:X} "
          + " ".join(f"{n}={m[i]:.2f}" for n, i in zip(WATCH, WI) if m[i] > 0))
mode = sys.argv[3]
if mode == "alarm":
    c = nr.Handheld(ROM)
    seq = [(2, "+time", 0.3), (4, None, 0), (5, "+alarm", 0.3), (7, None, 0), (8, "+alarm", 0.3), (10, None, 0),
           (11, "+time", 0.3), (13, None, 0), (14, "+alarm", 3.0), (18, None, 0)]
    t = 0
    for (tt, key, hold) in seq:
        show(c, f"before {key}@{tt}", run(c, tt))
        if key:
            c.press(key); w = run(c, tt + hold); c.press("-" + key[1:]); show(c, f"  holding {key}", w)
elif mode == "alarmset":
    # hold ALARM, then tap ru (minutes) a few times, release; then enable and wait for ring
    c = nr.Handheld(ROM)
    show(c, "boot", run(c, 2)); c.press("+time"); run(c, 2.3); c.press("-time")
    show(c, "clock", run(c, 3))
    c.press("+alarm"); show(c, "alarm held", run(c, 4))
    for i in range(3):
        c.press("+ru"); run(c, 4.3 + i); c.press("-ru"); w = run(c, 5 + i); show(c, f"  alarm+ru {i}", w)
    c.press("-alarm"); show(c, "released", run(c, 9))
    for k in ["+gamea", "+gameb", "+time", "+alarm"]:
        pass
elif mode == "miss":
    c = nr.Handheld(ROM); run(c, 1); c.press("+gamea"); run(c, 1.3); c.press("-gamea"); run(c, 2)
    for v in range(2, 9):
        f = lambda c, v=v: c.ram.__setitem__(0x2a, v)
        w = run(c, c.ticks / HZ + 4, force=f)
        show(c, f"2A forced {v}", w)
        # blink check: fraction of windows on, per watched segment
        arr = np.array([x for _, x in w])
        print("     per-window on fraction:", " ".join(f"{n}={arr[:, i].mean():.2f}" for n, i in zip(WATCH, WI) if arr[:, i].any()))
if mode == "ring":
    c = nr.Handheld(ROM)
    run(c, 2); c.press("+time"); run(c, 2.3); c.press("-time"); run(c, 4)
    c.press("+alarm"); run(c, 4.3); c.press("-alarm"); run(c, 5)
    c.press("+time"); run(c, 5.3); c.press("-time"); w = run(c, 6); show(c, "alarm on, time shown", w)
    print("clock 34..37:", [hex(c.ram[a]) for a in range(0x34, 0x38)], " alarm 24..27:", [hex(c.ram[a]) for a in range(0x24, 0x28)])
    for a in range(4): c.ram[0x24 + a] = c.ram[0x34 + a]
    tog = 0; pz = c.r & 1
    for k in range(12):
        t0 = c.ticks / HZ
        w = []
        while c.ticks < (t0 + 0.25) * HZ:
            w += run(c, c.ticks / HZ + 0.002)
            if (c.r & 1) != pz: pz ^= 1; tog += 1
        show(c, f"ring {k} toggles={tog}", w); tog = 0
    c.press("+time"); run(c, c.ticks / HZ + 0.3); c.press("-time"); w = run(c, c.ticks / HZ + 1); show(c, "after TIME", w)
if mode == "clockset":
    def clk(c): return " ".join(f"{c.ram[a]:X}" for a in range(0x34, 0x38)) + " | al " + " ".join(f"{c.ram[a]:X}" for a in range(0x24, 0x28))
    c = nr.Handheld(ROM)
    run(c, 2); print("boot   ", clk(c), "[39]", c.ram[0x39], "[3A]", c.ram[0x3a])
    c.press("+time"); run(c, 2.3); c.press("-time"); run(c, 3); print("time   ", clk(c))
    for k in ["ru", "rd", "lu", "ld"]:
        t = c.ticks / HZ; c.press("+" + k); run(c, t + 0.3); c.press("-" + k); run(c, t + 1.0); print(f"tap {k}  ", clk(c), "[39]", c.ram[0x39], "[3A]", c.ram[0x3a])
    t = c.ticks / HZ; c.press("+time"); run(c, t + 0.3)
    for k in ["ru", "lu"]:
        t = c.ticks / HZ; c.press("+" + k); run(c, t + 0.3); c.press("-" + k); run(c, t + 0.6); print(f"TIME held, tap {k}", clk(c))
    c.press("-time"); t = c.ticks / HZ
    t = c.ticks / HZ; c.press("+ru"); run(c, t + 3.0); c.press("-ru"); print("hold ru 3s", clk(c))
    t = c.ticks / HZ; c.press("+alarm"); run(c, t + 0.3); c.press("-alarm"); run(c, t + 1); print("alarm  ", clk(c), "[39]", c.ram[0x39], "[3A]", c.ram[0x3a])
    for k in ["ru", "lu"]:
        t = c.ticks / HZ; c.press("+" + k); run(c, t + 0.3); c.press("-" + k); run(c, t + 1.0); print(f"alarm shown, tap {k}", clk(c))
    t = c.ticks / HZ; run(c, t + 70); print("after 70 s", clk(c), "[39]", c.ram[0x39], "[3A]", c.ram[0x3a])
if mode == "clockset2":
    def clk(c): return "clock " + " ".join(f"{c.ram[a]:X}" for a in range(0x24, 0x28)) + " | alarm " + " ".join(f"{c.ram[a]:X}" for a in range(0x34, 0x38)) + f" [39]={c.ram[0x39]:X} [3A]={c.ram[0x3a]:X}"
    def combo(c, hold, tap, tag):
        t = c.ticks / HZ
        if hold: c.press("+" + hold); run(c, t + 0.2)
        t = c.ticks / HZ
        if tap: c.press("+" + tap); run(c, t + 0.1); c.press("-" + tap); run(c, t + 0.4)
        if hold: c.press("-" + hold)
        run(c, c.ticks / HZ + 0.5); print(f"{tag:26s}", clk(c))
    c = nr.Handheld(ROM); run(c, 2); print(f"{'boot':26s}", clk(c))
    combo(c, None, "ru", "boot: tap ru")
    combo(c, None, "lu", "boot: tap lu")
    c = nr.Handheld(ROM); run(c, 2)
    combo(c, "time", None, "TIME")
    for hold, tap in [("time", "gamea"), ("time", "gameb"), ("time", "ru"), ("time", "rd"), ("gamea", "ru"), ("alarm", "gamea"), ("alarm", "ru"), (None, "gamea")]:
        combo(c, hold, tap, f"hold {hold} tap {tap}")
