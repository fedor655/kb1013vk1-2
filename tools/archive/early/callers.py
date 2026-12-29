# find long transfers (SSR x ; TR/TRS y) and which pages they can target (cb=0/1); mark executed sources
import sys, json, glob, numpy as np
sys.path.insert(0, sys.argv[2])
from sm5a_emu import lfsr_next, disasm
b = np.load(sys.argv[1]).astype(np.int32)
pm = {0: 1, 1: 0, 16: 28, 17: 29, 18: 27, 19: 26, 28: 21}
for kv in open(sys.argv[3]).read().strip().split(","): p, j = kv.split(":"); pm[int(p)] = int(j)
cov = set()
for f in glob.glob(sys.argv[4] + "/*.json"): cov |= set(json.load(open(f))["cov"])
want = set(int(x) for x in sys.argv[5].split(","))
def byte(p, r): return sum(int(b[r, 30 * g + pm[p]]) << g for g in range(8)) if r < 63 else 0x80
for p in range(29):
    r = 0; prev = None
    for i in range(63):
        v = byte(p, r); nr = lfsr_next(r)
        if v in (0x5e, 0x5f): nr = lfsr_next(nr)
        if prev is not None and (prev[1] & 0xf0) == 0x70 and v >= 0x80:
            su = prev[1] & 0xf
            for cb in (0, 1):
                tp = cb << 4 | su
                if tp in want:
                    ex = "EXEC" if (p * 64 + prev[0]) in cov else "unexec"
                    print(f"p{p:2d}:{prev[0]:02X} SSR {su:X}; {disasm(v)} -> page {tp} (cb={cb}) {ex}")
        prev = (r, v); r = nr
