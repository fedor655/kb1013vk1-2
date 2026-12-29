"""almost.py state.npz cycle quarter net [max=2] : series chains of one type from the net to its rail and the gates that block them in that moment"""
import sys; sys.path.insert(0, "../t"); from simlib import *
s = Sim("a113inv.json"); s.load(sys.argv[1]); cyc, q, n = int(sys.argv[2]), int(sys.argv[3]), s.net(sys.argv[4]); mx = int(sys.argv[5]) if len(sys.argv) > 5 else 2; ty = sys.argv[6] if len(sys.argv) > 6 else "p"
while s.n < cyc: s.cycle()
for _ in range(q + 1): s.quarter()
by = collections.defaultdict(list)
for t in s.T:
    if t["type"] == ty and t["s"] != t["d"]: by[t["s"]].append(t); by[t["d"]].append(t)
rail = s.VDD if ty == "p" else s.VSS; on = 0 if ty == "p" else 1; f = lambda k: s.nm.get(k, k); res = []
import heapq
# cheapest chains: cost = number of blocking gates
best = {}; H = [(0, 0, n, ())]; cnt = 0
while H and len(res) < 12:
    c, _, m, ch = heapq.heappop(H)
    if m in rail: res.append((c, ch)); continue
    if best.get(m, 99) + 1 < c or len(ch) > 14: continue
    best[m] = min(best.get(m, 99), c)
    for t in by[m]:
        o = t["d"] if t["s"] == m else t["s"]
        if any(o in (u["s"], u["d"]) for u in ch[:-1]) or o == n or (o in s.VSS if ty == "p" else o in s.VDD): continue
        if s.nm.get(o) is None and sum(u["g"] == o for u in s.T) > 4: continue
        cnt += 1; heapq.heappush(H, (c + (s.get(t["g"]) != on), cnt, o, ch + (t,)))
print(f"net {f(n)} = {s.get(n)} at cycle {cyc} q{q}; cheapest chains of {ty} to the rail:")
for c, ch in res:
    if c <= mx: print(f"  blocked by {c}: " + " ".join(f"{'' if s.get(t['g']) == on else '**'}{f(t['g'])}={s.get(t['g'])}({t['x']:.0f},{t['y']:.0f})" for t in ch))
