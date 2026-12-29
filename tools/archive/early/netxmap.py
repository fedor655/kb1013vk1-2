"""netxmap.py: map net ids between two builds by transistor terminals at the same position.
   import: m = netxmap.build(nl_a, nl_b) -> {net_a: net_b} (majority over terminals)."""
import collections


def build(a, b):
    key = {}
    for t in b["transistors"]:
        k = (round(t["x"]), round(t["y"]), t["type"])
        key[k] = t
    votes = collections.defaultdict(collections.Counter)
    for t in a["transistors"]:
        k = (round(t["x"]), round(t["y"]), t["type"])
        u = key.get(k)
        if u is None: continue
        votes[t["g"]][u["g"]] += 1
        sa, sb = {t["s"], t["d"]}, {u["s"], u["d"]}
        if len(sa) == 2 and len(sb) == 2:
            # pair the S/D by matching other evidence: try both orders, keep both votes (majority wins later)
            for x in sa:
                for y in sb: votes[x][y] += 0.5
        else:
            for x in sa:
                for y in sb: votes[x][y] += 1
    return {n: c.most_common(1)[0][0] for n, c in votes.items()}
