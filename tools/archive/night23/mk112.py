"""mk112.py : the ram112 overrides from the ram111 backup + the findings of 23 Dec (writes chip/overrides_chip.json and overrides_inv.json)"""
import json, os
C = r"D:/kb1013vk1-2/chip"; N = r"D:/kb1013-work"
ov = json.load(open(C + "/backup_ram111/overrides_chip.json", encoding="utf-8")); X = "23 Dec: "
def drop(key, f):
    n0 = len(ov[key]); ov[key] = [e for e in ov[key] if not f(e)]; print(f"{key}: -{n0 - len(ov[key])}")
# 1. chan.py stripes are metal traces over a continuous diffusion (no dark frame), not gates
ov["channels"] = False; ov.pop("chan_exclude")
drop("sub_cuts", lambda e: (e[0] == "D" and e[1] in (7516, 8667, 8691)))
drop("add_transistors", lambda a: (a["x"], a["y"]) in ((2450, 6495), (8667, 4497), (8691, 4497)))
drop("cut_edges", lambda e: e[:3] == ["ghost", 2452, 6494])
drop("drop_transistors", lambda e: "chan.py" in e[3])
# 2. false contacts and gates read as contacts
rf = json.load(open(N + "/out/ringf.json")); th = json.load(open(N + "/out/thing.json"))
cross = [(rf[i]["x"], rf[i]["y"]) for i in [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 21, 22, 23, 24, 26, 27, 165, 166, 167]]
cross += [(th[i]["x"], th[i]["y"]) for i in [1, 2, 6, 7, 15, 25, 26, 32, 33, 35, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 52]] + [(6874, 2236), (7589, 3972), (2158, 6724), (1536, 4195), (8957.5, 2397)]
ov["cross"] = [[x, y, 3, X + "metal crosses a strip: pale patch without a dark frame on the strip's axis, no contact"] for x, y in cross]
gw = [(2723, 731), (2005, 6715.5), (8882, 6795), (8890, 6943)] + [(th[i]["x"], th[i]["y"]) for i in [0, 3, 22, 23, 24, 27, 28, 29, 30, 31, 51]]
cp = [(th[i]["x"], th[i]["y"]) for i in [18, 19, 34, 36, 37, 38]]
ov["gatewin"] = [[x, y, 4, X + "gate window (ears) read as a contact"] for x, y in gw] + [[x, y, 4, X + "MOS capacitor window read as a contact"] for x, y in cp]
# 3. false gates: the strip runs through
w = [(5894.5, 1001), (5938, 1023), (7374, 938), (5114, 1204), (7452, 1349), (7383, 1412), (8473, 5966)]
ov["wires"] = [[x, y, 4, X + "pale crossing read as a gate"] for x, y in w]
ov["drop_transistors"] += [[x, y, 4, X + "between two contacts of one metal bar / a contact, no gate"] for x, y in [(7074, 1328), (7097, 1328), (2426, 3445), (6524, 3350), (7465, 3618), (4719, 4734), (9037, 5553), (8857, 5785), (8857, 5864), (9246, 6291), (2473, 6495), (1178, 6696), (4469, 6659), (4522, 6659), (8668, 6710), (5678, 6770), (7217, 6996), (7218, 6970), (7217, 7075), (7217, 7101), (7217, 7127), (8561, 5921), (1115, 3818)]]
# 4. capacitors of the register column (to the VDD column and to the guard strip)
ov["caps"] = [["box", 8672, 1260, 8700, 4400, "p", X + "windows inside the p+ guard strip x ~8690: storage capacitors of the register nodes"], ["box", 8672, 1260, 8700, 4400, "n", X + "same, typed n"], ["box", 8585, 1280, 8607, 4345, "p", X + "windows inside the row strips under the VDD column x ~8597: storage capacitors"]]
# 5. line B, the display strobe, VDD column and the TEST line
drop("joins", lambda e: e[0] == "M" and e[1] == 8075 and e[2] == 1132 and e[4] == 8093)
J = lambda *a: ov["joins"].append(list(a[:-1]) + [X + a[-1]])
J("M", 8074, 1134, "M", 8074, 1106, "line B goes straight on under the dirt speck (ghost of the metal)")
J("D", 8064, 1107, "D", 8046, 1131, "output of the inverter of 847 -> display strobe line 107")
ov["drop_pieces"].append(["D", 8590, 1390, X + "halo between the contacts (8577,1400) and (8602,1400): tied the TEST line to the VDD column"])
ov["drop_pieces"].append(["D", 8668, 1644, X + "halo between the output contacts of register rows 4 and 5 (8668,1632) / (8668,1655)"])
J("D", 8803, 1131, "D", 8803, 1085, "TEST line: n+ underpass goes on to the contact (8869,1086)")
J("M", 2617, 4200, "M", 2617, 4246, "TEST line: underpass x 2617, y 4205-4240 under the line y 4224")
# 6. RAM row decoder: two inverters
ov["sub_cuts"] += [["M", 2477, 2186, 2477, 2206, X + "RAM row decoder"], ["M", 2521, 2186, 2521, 2206, X + "RAM row decoder"]]
ov["add_transistors"] += [dict(x=2467, y=1958.5, type="n", orient="v", g=["M", 2467, 1950], s=["D", 2467, 1946], d=["D", 2472, 1969], note=X + "RAM row decoder n"), dict(x=2512, y=1958.5, type="n", orient="v", g=["M", 2512, 1950], s=["D", 2505, 1946], d=["D", 2518, 1969], note=X + "RAM row decoder n")]
json.dump(ov, open(C + "/overrides_chip.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
ov["rom"]["bits"] = C + "/rom/rom_bits_inv.npy"; json.dump(ov, open(C + "/overrides_inv.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print({k: len(v) for k, v in ov.items() if isinstance(v, list)})
