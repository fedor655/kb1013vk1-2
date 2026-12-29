import sys, json, collections; P = r"D:/kb1013vk1-2/tools"; sys.path.insert(0, P)
import swsim3
nl = json.load(open(sys.argv[1])); L = [4249, 4136, 3585, 948, 903, 913, 920, 876]
c = swsim3.Chip(nl); print("init", c.iterations(), len(c.pending()), [c.get(n) for n in L])
c.drive(3585, 1)
for h in range(12):
    if h == 6: c.drive(3585, None); print("released")
    c.drive(4249, 1 - h % 2); r = c.settle(6000); print(h, 1 - h % 2, "".join(str(c.get(n)) for n in L), "settled", r, c.iterations(), len(c.pending()))
print(collections.Counter(c.pending()).most_common(40))
