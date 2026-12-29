"""prep.py : the netlist of the live page (data/netlist.js, exactly what the browser runs) -> in.bin for mut.c, and a scenario of buttons and random memory -> scen_<name>.bin"""
import json, base64, struct, sys, random, collections, numpy as np
P = "D:/kb1013vk1-2/"
def load():
    t = open(P + "live/data/netlist.js", encoding="utf8").read(); a, b = t.split(";\nCHIP.data=\"", 1); H = json.loads(a[len("window.CHIP="):]); raw = base64.b64decode(b.rsplit("\"", 1)[0]); D = {k: np.frombuffer(raw, np.dtype(ty), n, off) for k, (off, n, ty) in H["blocks"].items()}; return H, D
def ram_not(H, D):
    """the other node of every memory cell: the two transistors with gate q pull it"""
    nd = H["nd"]; rail = set(D["vdd"].tolist()) | set(D["vss"].tolist()); by = collections.defaultdict(list); g, a, b = (D[k][:nd].tolist() for k in ("gate", "a", "b"))
    for i in range(nd):
        if a[i] in rail or b[i] in rail: by[g[i]].append(b[i] if a[i] in rail else a[i])
    out = []
    for cell in H["reg"]["ram"]:
        for q in cell:
            c = collections.Counter(by[q]).most_common(1)[0]; assert c[1] >= 2, (q, by[q]); out.append(c[0])
    return out
if __name__ == "__main__":
    H, D = load(); I = lambda x: np.asarray(x, np.int32).tobytes(); r = H["reg"]; nq = ram_not(H, D)
    with open("in.bin", "wb") as f:
        f.write(I([H["n"], H["nd"], H["np"], len(D["vdd"]), len(D["vss"]), H["nt"]])); f.write(struct.pack("<f", H["romc"]))
        for k in ("type", "gate", "a", "b"): f.write(I(D[k][:H["nd"]]))
        f.write(np.asarray(D["cond"][:H["nd"]], np.float32).tobytes()); f.write(np.asarray(D["cap"], np.float32).tobytes()); f.write(I(D["delay"])); f.write(I(D["ra"])); f.write(I(D["rb"])); f.write(np.asarray(D["rm"], np.uint32).tobytes()); f.write(I(D["wl"])); f.write(I(D["vdd"])); f.write(I(D["vss"])); f.write(I(D["io"]))
        for k in ("pl", "pg", "ir", "acc", "wp", "w"): f.write(I(r[k]))
        f.write(I([q for c in r["ram"] for q in c])); f.write(I(nq))
    print("nets", H["n"], "transistors", H["nt"], "logic+memory", H["nd"])
    BTN = dict(time=(1, 1), gameb=(1, 2), gamea=(1, 4), alarm=(1, 8), rd=(0, 1), ru=(0, 2), ld=(0, 4), lu=(0, 8)); names = ("ru", "rd", "lu", "ld", "gamea", "gameb", "time", "alarm")
    for name, seed, cyc, scr in (("a", 1, 80000, 260), ("b", 2, 400000, 700), ("c", 3, 1000000, 1500), ("d", 4, 600000, 0)):
        rnd = random.Random(seed); rows = np.zeros((cyc, 2), np.uint8); t = 300
        while t < cyc - 100:                                  # every button press is long enough to be noticed; the pauses are short
            b = rnd.choices(names, (10, 10, 10, 10, 3, 3, 2, 2))[0]; d = rnd.randint(500, 4000); q, v = BTN[b]; rows[t:t + d, q] |= v; t += d + rnd.randint(100, 2500)
        ev = []; t = 200
        while scr and t < cyc - 50:
            dg = rnd.sample(range(65), rnd.choice((1, 2, 4, 8, 20, 65))); ev.append((t, [(x, rnd.choice((0, 1, 2, 4, 8, 15, rnd.randrange(16)))) for x in dg])); t += rnd.randint(scr // 3, scr * 2)
        with open(f"scen_{name}.bin", "wb") as f:
            f.write(I([cyc, len(ev)])); f.write(rows.tobytes())
            for t, dg in ev: f.write(I([t, len(dg)] + [z for q in dg for z in q]))
        print("scenario", name, cyc, "cycles, memory shaken", len(ev), "times")
