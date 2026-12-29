"""flags.py : which nets of the chip hold the skip flag and the carry of the program: they agree with the reference at every single step"""
import sys; sys.path.insert(0, "../t"); from lock import *
c = Lock(sys.argv[1]); K = player(3, 10 ** 6); c.begin(); A, SK, CY = [], [], []; ref0 = c.ref
def ref():
    if not c.r.unk: A.append(c.s.c.state().copy()); SK.append(int(c.r.skip)); CY.append(int(c.r.c))
    ref0()
c.ref = ref
for i in range(int(sys.argv[2])):
    e = c.one(K.get(i)); assert not e, e
A = np.array(A); T = c.s.T; net = c.s.c.net; gc = collections.Counter(t["g"] for t in T); pos = {}
for t in T:
    for q in "gsd": pos.setdefault(t[q], []).append((round(t["x"]), round(t["y"]), t["type"], q))
for name, v in (("skip", np.array(SK)), ("carry", np.array(CY))):
    print(name, "steps", len(v), "ones", int(v.sum())); d = (A != v[:, None]).sum(0); o = np.argsort(np.minimum(d, len(v) - d))[:14]
    for k in o: n = int(net[k]); print(f"   net {n:6d} differs {int(min(d[k], len(v) - d[k])):5d} {'same' if d[k] < len(v) / 2 else 'inverted'} gates {gc[n]} at {pos[n][:3]}")
