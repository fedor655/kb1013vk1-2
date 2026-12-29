"""netbits.py <snap.npz> net [net ...] [key=p] : per sub-phase, each net's value statistics over the cycles and its best
match with a bit of the key byte (b = this fetch, p = the previous one): agreement with bit k or NOT bit k."""
import sys, numpy as np
a = sys.argv[1:]; opt = dict(x.split("=", 1) for x in a if "=" in x); nets_q = [int(x) for x in a[1:] if "=" not in x]
z = np.load(a[0]); snaps, nets, ph = z["snaps"], list(z["nets"]), z["snapph"]
keys = [str(k) for k in z["reckeys"]]; R = {k: z["rec"][:, i] for i, k in enumerate(keys)}
byte = R["byte"].astype(np.int64); sh = {"b": 0, "p": 1, "q": 2}[opt.get("key", "p")]
kb = np.roll(byte, sh); kb[:sh] = -1; ok = kb >= 0
for n in nets_q:
    if n not in nets: print(n, "not in the snapshot"); continue
    i = nets.index(n); out = []
    for jj, j in enumerate(ph):
        v = snaps[ok, jj, i]; b = kb[ok]
        f1 = (v == 1).mean(); f0 = (v == 0).mean()
        best = max([(((v == ((b >> k) & 1)).mean()), f"b{k}") for k in range(8)] + [(((v == 1 - ((b >> k) & 1)).mean()), f"~b{k}") for k in range(8)])
        out.append(f"sp{j + 1}: 1 {f1:.2f} 0 {f0:.2f} ~{best[1]} {best[0]:.2f}")
    print(n, " | ".join(out))
