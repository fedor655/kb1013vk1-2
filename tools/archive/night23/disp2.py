"""disp2.py nl load.pkl cycles out.json : nets that repeat the display registers (W = O, W' = OX), BP, MX, R, CB, RSUB of the reference"""
import sys; sys.path.insert(0, "../t"); from cosim import *
c = Co(sys.argv[1]); c.load(sys.argv[2]); N = int(sys.argv[3]); r = c.r; H = {}
def snap(): return tuple(r.ox) + tuple(r.o) + (r.bp & 15, r.mx, r.r, r.cb, int(r.rsub), r.gamma, r.c, int(r.skip))
def note(): 
    for k in range(note.n, c.base + len(r.seq)): H[k] = snap()
    note.n = c.base + len(r.seq)
note.n = c.base + len(r.seq); st0 = r.step
def step(): st0(); note()
r.step = step; NN = len(c.s.c.net); V = np.zeros((N, (NN + 7) // 8), np.uint8); KEY = dict((int(a.split(':')[0]), a.split(':')[1]) for a in (sys.argv[5] if len(sys.argv) > 5 else '').split('/') if a); P0 = np.zeros(N, np.int64)
for i in range(N):
    ok = c.cyc(KEY.get(i)); V[i] = np.packbits(c.s.c.state());
    if not ok: print('DIFFERENCE at step', c.step(), f'chip {c.s.addr():03X}:{c.s.ir():02X} reference {fold(c.r.seq[c.pos]):03X}'); N = i; V = V[:N]; P0 = P0[:N]; break
    P0[i] = c.step()
lo = min(H); I = np.arange(6, N - 1); I = I[(P0[I] - 6 >= lo)]; D = [k for k in range(lo + 1, max(H)) if H[k] != H[k - 1]]; D = np.array([k for k in D if H[k][:18] != H[k - 1][:18] or H[k][18:21] != H[k - 1][18:21]]); I = np.array([i for i in I if len(D) and np.abs(D - P0[i]).min() <= 5]); print('cycles', N, 'changes', len(D), 'sampled', len(I)); V = np.unpackbits(V[I], axis=1)[:, :NN]; P0 = P0[I]; I = np.arange(len(I)); names = [f"W-{j}.{b}" for j in range(9) for b in range(4)] + [f"W{j}.{b}" for j in range(9) for b in range(4)] + [f"BP{b}" for b in range(4)] + ["MX"] + [f"R{b}" for b in range(4)] + ["CB", "RSUB", "GAMMA", "C", "SKIP"]
def bits(t): return [t[j] >> b & 1 for j in range(18) for b in range(4)] + [t[18] >> b & 1 for b in range(4)] + [t[19]] + [t[20] >> b & 1 for b in range(4)] + list(t[21:26])
B = {k: bits(v) for k, v in H.items()}; gc = collections.Counter(t["g"] for t in c.s.T); pos = {}
for t in c.s.T:
    for k in "sdg": pos.setdefault(t[k], (round(t["x"]), round(t["y"])))
net = [int(n) for n in c.s.c.net]; mv = np.nonzero(V.min(0) != V.max(0))[0]; VV = V[:, mv].astype(np.float32); out = {}
for j, nme in enumerate(names):
    best = []; tog = None
    for sh in (-1, 0, 1, 2, 3):
        w = np.array([B[P0[i] - sh][j] if P0[i] - sh in B else 0 for i in I], np.float32)
        if sh == 0: tog = int((w[1:] != w[:-1]).sum()); cst = w.min() == w.max()
        m = (VV[I].T @ w + (1 - VV[I]).T @ (1 - w)) / len(I)
        for inv, mm in ((0, m), (1, 1 - m)):
            for x in np.argsort(-mm)[:8]: best.append((round(float(mm[x]), 4), inv, net[mv[x]], gc[net[mv[x]]], pos.get(net[mv[x]]), sh))
    if cst: print(nme, "constant"); continue
    best.sort(key=lambda z: (-z[0], -z[3])); seen = set(); keep = []
    for z in best:
        if z[2] not in seen: seen.add(z[2]); keep.append(z)
    out[nme] = keep[:8]; print(f"{nme} toggles {tog}:", " ".join(f"{z[0]}{' NOT' if z[1] else ' '}{z[2]}({z[3]}g)@{z[4][0]},{z[4][1]}+{z[5]}" for z in keep[:4]))
json.dump(out, open(sys.argv[4], "w"))
