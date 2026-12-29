import sys, json, collections; P = r"D:/kb1013vk1-2/tools"; sys.path.insert(0, P)
import swsim3
nl = json.load(open(sys.argv[1])); L = [4249, 4297, 4298, 4308, 4303, 4306, 4136, 948, 903, 913, 920]
c = swsim3.Chip(nl); print("init", c.iterations(), len(c.pending()), [c.get(n) for n in L])
for h in range(8):
    c.drive(4249, 1 - h % 2); tr = []; last = None
    for u in range(300):
        c.settle(1) if u else c.settle(0); s = "".join(str(c.get(n)) for n in L)
        if s != last: tr.append((u, s)); last = s
    r = c.settle(4000); print(h, 1 - h % 2, tr[:14], "settled", r, c.iterations(), len(c.pending()))
print(collections.Counter(c.pending()))
