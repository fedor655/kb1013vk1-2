import sys, os, numpy as np
work, P = sys.argv[1], sys.argv[2]
prof = np.load(os.path.join(work, "rom_prof.npy"))        # chains x (r0-80 .. r0+20)
off = 80                                                     # index of r0
bits = np.load(os.path.join(P, "chip/rom/rom_bits.npy"))
for c0 in (134, 135, 136, 137):
    c = c0 - 132 + off
    for w in (3, 4, 5):
        m = prof[:, c - w:c + w + 1].min(1)
        h = np.histogram(m, bins=[0, 70, 90, 100, 110, 130, 150, 255])[0].tolist()
        print(f"center {c0} w={w}: cells(<100) {int((m < 100).sum())}  hist {h}")
c = 136 - 132 + off
m = prof[:, c - 4:c + 5].min(1)
new0 = (m < 100).astype(np.uint8)
print("changed vs old row0:", int((new0 != bits[0]).sum()), " new density", new0.mean().round(3))
print("ambiguous (90..115):", int(((m > 90) & (m < 115)).sum()))
np.save(os.path.join(work, "row0_new.npy"), new0); np.save(os.path.join(work, "row0_mins.npy"), m)
