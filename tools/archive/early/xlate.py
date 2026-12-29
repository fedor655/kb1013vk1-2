"""xlate.py <old_netlist> <new_netlist> id [id ...]: translate net ids between builds by anchor devices.
Net numbers change from build to build, device positions do not: for every old id the devices that touch it are
looked up at the same position (and type) in the new netlist and the same terminal is taken; majority vote.
As a module: xlate(old_nl, new_nl, ids) -> {old: new or None}."""
import sys, json, collections


def _index(T):
    ix = collections.defaultdict(list)
    for t in T: ix[(t["type"], round(t["x"]), round(t["y"]))].append(t)
    return ix


def xlate(old, new, ids):
    To, Tn = old["transistors"], new["transistors"]
    ix = _index(Tn)
    touch = collections.defaultdict(list)
    want = set(ids)
    for t in To:
        for k in ("g", "s", "d"):
            if t[k] in want: touch[t[k]].append((t, k))
    out = {}
    for n in ids:
        votes = collections.Counter()
        for t, k in touch.get(n, [])[:400]:
            cand = []
            for dx in (0, -1, 1):
                for dy in (0, -1, 1):
                    cand += ix.get((t["type"], round(t["x"]) + dx, round(t["y"]) + dy), [])
            cand = [u for u in cand if abs(u["x"] - t["x"]) < 0.6 and abs(u["y"] - t["y"]) < 0.6]
            if len(cand) != 1: continue
            u = cand[0]
            if k == "g": votes[u["g"]] += 2
            else:
                # S/D may be listed the other way round: use the old partner terminal to decide
                o = t["d"] if k == "s" else t["s"]
                if u[k] is not None and (u["d" if k == "s" else "s"] != u[k]): votes[u[k]] += 1
        out[n] = votes.most_common(1)[0][0] if votes else None
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    old, new = json.load(open(a[0])), json.load(open(a[1]))
    r = xlate(old, new, [int(v) for v in a[2:]])
    print(" ".join(f"{k}->{v}" for k, v in r.items()))
