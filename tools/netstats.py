"""Quick quality metrics of the chip netlist (to compare extraction runs).

Usage: python -I netstats.py <chip_netlist.json> [N]
"""
import sys, json
from collections import Counter, defaultdict

nl = json.load(open(sys.argv[1])); N = int(sys.argv[2]) if len(sys.argv) > 2 else 6
T = nl["transistors"]
rom = [t for t in T if str(t.get("tile", "")).startswith("ROM") or t.get("rom")]
logic = [t for t in T if t not in rom]
sd = defaultdict(Counter); g = Counter()
for t in T:
    for k in ("s", "d"):
        if t[k] is not None: sd[t[k]][t["type"]] += 1
    if t["g"] is not None: g[t["g"]] += 1
nets = set(sd) | set(g)
name = {int(k): v.get("name") for k, v in nl["nets"].items() if v.get("name")}
print(f"transistors {len(T)} (logic {len(logic)}: n {sum(t['type'] == 'n' for t in logic)} p {sum(t['type'] == 'p' for t in logic)}; ROM {len(rom)})  nets {len(nets)}")
print("missing terminals: g", sum(t["g"] is None for t in T), " s/d", sum((t["s"] is None) + (t["d"] is None) for t in T))
for ty in ("p", "n"):
    top = sorted(sd, key=lambda n: -sd[n][ty])[:N]
    print(f"most {ty} S/D:", ", ".join(f"{n}{'(' + name[n] + ')' if n in name else ''}:{sd[n][ty]}" for n in top))
gate_only = [n for n in g if not sd[n] and n not in name]
print(f"gate-only nets {len(gate_only)} ({sum(g[n] for n in gate_only)} gates)")
one_sd = [n for n in sd if sum(sd[n].values()) == 1 and not g[n] and n not in name]
print(f"dangling S/D (1 terminal, no gate) {len(one_sd)}")
# stages: transistors whose S/D nets reach a rail within the channel-connected component
vdd = max(sd, key=lambda n: sd[n]["p"]); vss = max(sd, key=lambda n: sd[n]["n"])
adj = defaultdict(set)
for i, t in enumerate(logic):
    for k in ("s", "d"):
        if t[k] is not None and t[k] not in (vdd, vss): adj[t[k]].add(i)
seen = [False] * len(logic); comps = []
for i in range(len(logic)):
    if seen[i]: continue
    st = [i]; seen[i] = True; c = []
    while st:
        j = st.pop(); c.append(j)
        for k in ("s", "d"):
            n = logic[j][k]
            if n is None or n in (vdd, vss): continue
            for m in adj[n]:
                if not seen[m]: seen[m] = True; st.append(m)
    comps.append(c)
def rails(c):
    r = set()
    for j in c:
        for k in ("s", "d"):
            if logic[j][k] == vdd: r.add("V")
            if logic[j][k] == vss: r.add("G")
    return r
cnt = Counter("".join(sorted(rails(c))) or "-" for c in comps)
print(f"stages {len(comps)} by rails touched (V=net {vdd}, G=net {vss}):", dict(cnt))
# health of the random logic (ROM excluded): a transistor is "complete" when its gate net is
# driven (some source/drain or a name on it) and both its source and drain nets reach
# something else (another terminal, a gate or a name)
isl = lambda t: t not in rom
drv = lambda n: n is not None and (sum(sd[n].values()) > 0 or n in name)
con = lambda n: n is not None and (sum(sd[n].values()) > 1 or g[n] > 0 or n in name)
ok = sum(1 for t in logic if drv(t["g"]) and con(t["s"]) and con(t["d"]))
und = sum(1 for t in logic if not drv(t["g"]))
dsd = sum(1 for t in logic for k in ("s", "d") if not con(t[k]))
mixed = [n for n in sd if sd[n]["p"] >= 5 and sd[n]["n"] >= 5]
print(f"logic: complete {ok}/{len(logic)} ({100.0 * ok / max(1, len(logic)):.1f}%), undriven gates {und}, "
      f"dangling S/D terminals {dsd}; mixed nets (>=5 p and >=5 n S/D) {len(mixed)}: "
      + ", ".join(f"{n}:{sd[n]['p']}p/{sd[n]['n']}n" for n in sorted(mixed, key=lambda n: -(sd[n]['p'] + sd[n]['n']))[:6]))
