"""cover.py : how much of the program the exam has gone through: the reference plays the same seeded players; which addresses, commands, kinds of commands were carried out"""
import sys; sys.path.insert(0, "../t"); from lock import *
rom = rom_from_bits(os.path.join(P, "chip", "rom", "rom_bits.npy")); seen = collections.Counter(); ops = collections.Counter(); skips = 0; t0 = time.time()
for seed, N in [(k, 2000000) for k in (1, 2, 3, 4, 5)] + [(k, 4000000) for k in (11, 12, 13, 14, 15, 21, 22, 23, 24, 25)]:
    r = Ref2(rom); r.reset(); r.gamma = 1; K = player(seed, N); i = 0; r.seq = []
    while i < N:
        for q in (K.get(i),):
            if q: r.press(q)
        pc = r.pc; sk = r.skip; h = r.halt; r.seq = []; r.step(); n = max(1, len(r.seq))
        for j in range(i + 1, i + n):
            if K.get(j): r.press(K[j])
        i += n
        if h: continue
        for a in r.seq:
            if a >= 0: seen[fold(a)] += 1
        if sk: skips += 1
        else: ops[int(rom[fold(pc)])] += 1
used = json.load(open(os.path.join(P, "live", "..", "chip", "exam_t114i", "reach.json"))) if os.path.exists(os.path.join(P, "chip", "exam_t114i", "reach.json")) else None
print("addresses gone through", len(seen), "different command bytes", len(ops), "skipped commands", skips, f"{time.time() - t0:.0f} s"); json.dump(dict(seen=sorted(seen), ops={f"{k:02X}": v for k, v in sorted(ops.items())}), open("../out/cover.json", "w"))
