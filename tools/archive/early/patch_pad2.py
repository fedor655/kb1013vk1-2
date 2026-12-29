import sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (s.count(a), a[:80])
    s = s.replace(a, b)
# contact_probe: a dark-cut pad's rays stop at any other opening
rep('''    found, small = Counter(), Counter()
    for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):''', '''    found, small = Counter(), Counter()
    own, padw = w.get("region", 0), bool(w.get("pad"))
    for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):''')
rep('''                if not (0 <= xx < Ww and 0 <= yy < Hh): break
                r = reg[yy, xx]
                if r and is_diff(rcls[r]):
                    if area[r - 1] >= P["contact_min_reg"]:''', '''                if not (0 <= xx < Ww and 0 <= yy < Hh): break
                # a dark-cut pad's rays do not cross another opening: a gate in line with the pad
                # has the transistor's other side behind it, not this contact's diffusion
                if padw and win_core[yy, xx] and creg[yy, xx] != own: break
                r = reg[yy, xx]
                if r and is_diff(rcls[r]):
                    if area[r - 1] >= P["contact_min_reg"]:''')
rep('''        contacts.append(dict(id=w["id"], x=w["cx"], y=w["cy"], metal=g, diff=dregs))''',
    '''        contacts.append(dict(id=w["id"], x=w["cx"], y=w["cy"], metal=g, diff=dregs, **({"pad": True} if w.get("pad") else {})))''')
open(p, "w", encoding="utf-8").write(s)
print("extract ok")
