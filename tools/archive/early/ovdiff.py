"""ovdiff.py <old.json> <new.json> [width]: entries added / removed per key between two override files (notes cut to width)."""
import sys, json
a = json.load(open(sys.argv[1], encoding="utf-8")); b = json.load(open(sys.argv[2], encoding="utf-8"))
W = int(sys.argv[3]) if len(sys.argv) > 3 else 160
def key(e): return json.dumps(e, ensure_ascii=False, sort_keys=True)
def show(e):
    if isinstance(e, dict):
        n = e.get("note", ""); h = {k: v for k, v in e.items() if k != "note"}
        return f"{json.dumps(h, ensure_ascii=False)}  | {n[:W]}"
    if isinstance(e, list):
        n = e[-1] if e and isinstance(e[-1], str) and len(e[-1]) > 12 else ""
        h = e[:-1] if n else e
        return f"{json.dumps(h, ensure_ascii=False)}  | {n[:W]}"
    return str(e)[:W]
for k in sorted(set(a) | set(b)):
    va, vb = a.get(k), b.get(k)
    if isinstance(va, list) or isinstance(vb, list):
        sa = {key(e): e for e in (va or [])}; sb = {key(e): e for e in (vb or [])}
        add = [sb[x] for x in sb if x not in sa]; rem = [sa[x] for x in sa if x not in sb]
        for e in add: print(f"+ {k}: {show(e)}")
        for e in rem: print(f"- {k}: {show(e)}")
    elif key(va) != key(vb):
        if isinstance(va, dict) and isinstance(vb, dict):
            for kk in sorted(set(va) | set(vb)):
                if key(va.get(kk)) != key(vb.get(kk)): print(f"~ {k}.{kk}: {str(va.get(kk))[:W]} -> {str(vb.get(kk))[:W]}")
        else: print(f"~ {k}: {str(va)[:W]} -> {str(vb)[:W]}")
