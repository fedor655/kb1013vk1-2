import sys, json
sys.path.insert(0, r"D:/kb1013vk1-2/tools")
import swsim2
nl=json.load(open(sys.argv[1]))
c=swsim2.Chip(nl)
W=[4272,4320,4321,4324,4322,4329,4337,4326,4331,4336,4159]
print("      "+" ".join(f"{w:>5}" for w in W))
for h in range(6):
    c.drive(4272, 1 if h%2==0 else 0)
    for step in (1,2,3,5,10,50,3000):
        ok=c.settle(step)
        print(f"h{h} s{step:<4}"+" ".join(f"{c.get(w):>5}" for w in W)+f"  ok={ok} it={c.iterations()}")
        if ok: break
