"""eared.py <work> [nsamp] : "contacts" whose surroundings look like a gate (EXTRACT_CONTLOG run):
two different diffusion regions of one type on opposite sides, no diffusion on the other two"""
import sys, os, json, random
from collections import Counter, defaultdict
work = sys.argv[1]; nsamp = int(sys.argv[2]) if len(sys.argv) > 2 else 30
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
_nl = json.load(open(os.path.join(work, "chip_netlist.json")))
_rx = [t["x"] for t in _nl["transistors"] if t["tile"] == "RAM"]; _ry = [t["y"] for t in _nl["transistors"] if t["tile"] == "RAM"]
RAMBOX = (min(_rx) - 15, min(_ry) - 15, max(_rx) + 15, max(_ry) + 15); print("RAM box", RAMBOX)
del _nl
rows = []
for t in tiles:
    f = os.path.join(work, "tiles", t["id"], "dbg_windows.jsonl")
    if not os.path.exists(f): continue
    cx0, cy0, cx1, cy1 = t["core"]
    for line in open(f):
        w = json.loads(line)
        gx, gy = w["cx"] + t["ox"], w["cy"] + t["oy"]
        if not (cx0 <= gx < cx1 and cy0 <= gy < cy1): continue
        if RAMBOX[0] <= gx <= RAMBOX[2] and RAMBOX[1] <= gy <= RAMBOX[3]: continue
        w["gx"], w["gy"], w["tile"] = gx, gy, t["id"]
        rows.append(w)
def isd(p): return isinstance(p[0], int)
def pair(a, b):
    return isd(a) and isd(b) and a[0] != b[0] and a[3] == b[3] and a[2] >= 12 and b[2] >= 12
def nodiff(a, b): return not isd(a) and not isd(b)
def pattern(w):
    v = pair(w["up"], w["dn"]) and nodiff(w["lf"], w["rt"])
    h = pair(w["lf"], w["rt"]) and nodiff(w["up"], w["dn"])
    return "v" if v else ("h" if h else "-")
cnt = Counter(); size = defaultdict(Counter); samp = defaultdict(list)
for w in rows:
    p = pattern(w); k = (w["type"], p)
    cnt[k] += 1
    size[k][(w["x1"] - w["x0"], w["y1"] - w["y0"])] += 1
    samp[k].append(w)
for k in sorted(cnt): print(k, cnt[k], size[k].most_common(8))
print()
random.seed(1)
for k in (("contact", "v"), ("contact", "h")):
    L = samp[k]; random.shuffle(L)
    print(k, "sample:")
    for w in L[:nsamp]:
        print(f"  {w['gx']:.0f},{w['gy']:.0f} {w['tile']} {w['x1']-w['x0']}x{w['y1']-w['y0']} up={w['up'][:2]} dn={w['dn'][:2]} lf={w['lf'][:2]} rt={w['rt'][:2]} cp={w['cp']} m={w['metal']} rl={w['rl']} rr={w['rr']} ru={w['ru']} rd={w['rd']}")
json.dump([dict(x=w["gx"], y=w["gy"], tile=w["tile"], w=w["x1"] - w["x0"], h=w["y1"] - w["y0"], p=pattern(w),
                rl=w["rl"], rr=w["rr"], ru=w["ru"], rd=w["rd"]) for w in rows if w["type"] == "contact" and pattern(w) != "-"],
          open(os.path.join(work, "eared_contacts.json"), "w"))
