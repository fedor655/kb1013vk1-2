"""hist1.py : which corrections were made after build ram111, in which packet, how they group by their notes"""
import json, os, glob, collections, datetime as dt
P = "D:/kb1013vk1-2/"; N = "D:/kb1013-work/"
E = json.load(open(P + "progress/store/edits.json", encoding="utf-8")); cur = json.load(open(P + "chip/overrides_chip.json", encoding="utf-8")); K = ("joins", "metal_links", "sub_cuts", "cut_edges", "drop_transistors", "retype", "add_transistors", "chan_exclude", "drop_pieces", "contact_bars", "caps", "side_ties", "cross", "gatewin")
key = lambda k, e: k + json.dumps(e, ensure_ascii=False, sort_keys=True); have = {key(e["kind"], e["raw"]) for e in E if not e.get("gone")}
note = lambda e: e.get("note", "") if isinstance(e, dict) else e[-1] if isinstance(e[-1], str) and len(e[-1]) > 2 else ""
new = [(k, e) for k in K for e in cur.get(k, []) if key(k, e) not in have]; gone = [e for e in E if not e.get("gone") and key(e["kind"], e["raw"]) not in {key(k, e) for k in K for e in cur.get(k, [])}]
print("new", len(new), collections.Counter(k for k, _ in new)); print("gone", len(gone), collections.Counter(e["kind"] for e in gone))
S = {}
for f in sorted(glob.glob(N + "out/spec11*.json"), key=os.path.getmtime):
    d = json.load(open(f, encoding="utf-8"))
    for k in K:
        for e in d.get(k, []): S.setdefault(key(k, e), os.path.basename(f)[4:-5])
m = collections.Counter(S.get(key(k, e), "-") for k, e in new); print("packets", dict(m)); G = collections.defaultdict(list)
for k, e in new: G[(k, note(e)[:60])].append((S.get(key(k, e), "-"), e))
print("groups", len(G)); 
for (k, n), v in sorted(G.items(), key=lambda z: (-len(z[1]), z[0])): print(f"{len(v):4d} {k:16s} {'/'.join(sorted({a for a, _ in v}))[:40]:40s} | {n}")
