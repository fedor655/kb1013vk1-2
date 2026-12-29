"""ovedit.py <spec.json>: append entries to overrides_chip.json (keys joins / drop_transistors / add_transistors /
cut_edges ...: lists to extend) and rewrite chip/overrides_inv.json (same, rom.bits -> the inverted ROM bits)."""
import sys, json, os
P = r"D:/kb1013vk1-2/chip/overrides_chip.json"
C = r"D:/kb1013vk1-2/chip"
spec = json.load(open(sys.argv[1], encoding="utf-8"))
ov = json.load(open(P, encoding="utf-8"))
for k, v in sorted(spec.items(), key=lambda q: q[0] != "remove"):     # removals first: a new entry may match the pattern of the old one
    if k == "remove":                       # [[key, substring of the note], ...]
        for key, sub in v:
            n0 = len(ov[key]); ov[key] = [e for e in ov[key] if sub not in json.dumps(e, ensure_ascii=False)]
            print(f"removed {n0 - len(ov[key])} from {key}")
        continue
    ov.setdefault(k, []).extend(v); print(f"{k}: +{len(v)} -> {len(ov[k])}")
json.dump(ov, open(P, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
ov["rom"]["bits"] = os.path.join(C, "rom", "rom_bits_inv.npy").replace("\\", "/")
json.dump(ov, open(os.path.join(C, "overrides_inv.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("written both")
