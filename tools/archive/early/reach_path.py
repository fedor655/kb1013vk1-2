# Abstract reachability over the whole ROM for a page map; reports control-flow anomalies.
# usage: reach.py bits tools mapfile [fill]
import sys, collections, numpy as np
sys.path.insert(0, sys.argv[2])
from sm5a_emu import lfsr_next, disasm
bits = np.load(sys.argv[1]).astype(np.int32)
mp = {0: 1, 1: 0, 16: 28, 17: 29, 18: 27, 19: 26, 28: 21}
for kv in open(sys.argv[3]).read().strip().split(","): p, j = kv.split(":"); mp[int(p)] = int(j)
FILL = int(sys.argv[4], 0) if len(sys.argv) > 4 else 0x80
COL = np.zeros((30, 64), np.int32)
for g in range(8): COL[:, :63] |= (bits[:, 30 * g:30 * g + 30].T << g)
COL[:, 63] = FILL
def rom(pc):
    p, s = pc >> 6, pc & 63
    if p >= 29: p = 28
    return int(COL[mp[p], s])
def nx(pc): return (pc & ~63) | lfsr_next(pc & 63)
SKIPOPS = {0x50, 0x51, 0x52, 0x53, 0x58, 0x5a, 0x5b, 0x09, 0x64, 0x6c}
def can_skip(op):
    return op in SKIPOPS or (op & 0xfc) in (0x54, 0x14, 0x1c) or (0x30 <= op <= 0x3f and op != 0x3a)
seen = set(); exe = collections.defaultdict(set); par = collections.defaultdict(set); anom = collections.defaultdict(set)
callers = collections.defaultdict(set)
Q = collections.deque()
PAR = {}
cur = [None]
def push(st, why):
    if st not in seen: seen.add(st); Q.append(st); PAR[st] = cur[0]
# state: (pc, sub, su, cb, prev)  prev in {'s','l','o'}
push((15 << 6, 0, 15, 0, 'o'), "reset"); push((0, 0, 0, 0, 'o'), "wake")
while Q:
    pc, sub, su, cb, prev = Q.popleft(); cur[0] = (pc, sub, su, cb, prev)
    if (pc >> 6) >= 29: anom["page>=29"].add((pc, sub)); continue
    op = rom(pc); exe[pc].add(sub)
    n1 = nx(pc)
    if op in (0x5e, 0x5f): par[n1].add(pc); n1 = nx(n1)
    pcl = 's' if 0x70 <= op <= 0x7f else ('l' if 0x20 <= op <= 0x2f else 'o')
    def fall(n, su_=su, cb_=cb, pv=pcl): push((n, sub, su_, cb_, pv), "")
    def nx2(n):
        o2 = rom(n); m = nx(n)
        if o2 in (0x5e, 0x5f): m = nx(m)
        return m
    if 0x70 <= op <= 0x7f:
        if sub: anom["SSR in sub"].add(pc)
        fall(n1, su_=op & 15)
    elif op == 0x6d:
        if sub: anom["COMCB in sub"].add(pc)
        fall(n1, cb_=cb ^ 1)
    elif op in (0x6e, 0x6f):
        if not sub: anom["RTN in main"].add(pc)
    elif op >= 0xc0:
        y = op & 63
        if sub:
            if prev == 's': anom["SSR;TRS in sub"].add(pc)
            push((((pc >> 6) & ~3 | (y >> 4 & 3)) << 6 | (y & 15), 1, su, cb, 'o'), "")
        else:
            tgt = ((cb << 4 | su) << 6 | y) if prev == 's' else ((16 << 6) | y)
            callers[tgt].add(pc)
            push((tgt, 1, su, cb, 'o'), "")
            # return: su = page of return address; RTN / RTNS
            pg = pc >> 6
            push((n1, 0, pg & 15, cb, 'o'), ""); push((nx2(n1), 0, pg & 15, cb, 'o'), "")
    elif op >= 0x80:
        y = op & 63
        if sub: push(((pc & ~63) | y, 1, su, cb, 'o'), "")
        else: push((((cb << 4 | su) << 6) | y, 0, su, cb, 'o'), "")
    elif op == 0x5e and rom(nx(pc)) == 0:      # CEND -> halt -> wakeup at page 0
        push((0, 0, su, 0, 'o'), "")
        fall(n1)
    else:
        fall(n1)
        if can_skip(op): fall(nx2(n1))

targets = [int(x.split(":")[0]) * 64 + int(x.split(":")[1], 16) for x in sys.argv[5].split(",")]
for tg in targets:
    sts = [st for st in seen if st[0] == tg]
    if not sts: print("target", tg >> 6, f"{tg & 63:02X}", "NOT reached"); continue
    # shortest chain (BFS order => PAR chain is shortest)
    best = None
    for st in sts:
        ch = []; x = st
        while x is not None: ch.append(x); x = PAR[x]
        if best is None or len(ch) < len(best): best = ch
    print(f"target p{tg >> 6}:{tg & 63:02X} chain length {len(best)}")
    ch = best[::-1]; lines = []
    for i, (pc, sub, su, cb, pv) in enumerate(ch):
        op = rom(pc); prm = rom(nx(pc)) if op in (0x5e, 0x5f) else None
        jump = i + 1 < len(ch) and ch[i + 1][0] not in (nx(pc), nx(nx(pc)), nx(nx(nx(pc))))
        lines.append(f"p{pc >> 6}:{pc & 63:02X}{'s' if sub else ' '}cb{cb} {disasm(op, prm)}{' ->' if jump else ''}")
    print("   " + " | ".join(lines))
