"""build.py program.bin repo_folder : the open version of the netlist and the data of its web page.
The program that the factory put into the chip belongs to others.  Here the 6224 cells of the program memory are taken out and the cells of `program.bin` (1856 bytes, our own program)
are put into the same places; everything else is the chip as it was read from the photographs.  Writes netlist/*.csv, netlist/chip.json, web/data/{netlist,maps,names,faults}.js"""
import sys, os, json, base64, zlib, collections, csv, re
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); P = os.path.dirname(os.path.dirname(HERE)); sys.path[:0] = [os.path.join(P, "tools"), os.path.join(P, "live"), HERE]
SRC = os.path.join(P, "chip", "chip_netlist_t114o_prom.json")
# registers of the processor as wires of the netlist (net numbers, lowest bit first; - = opposite level), see tools/dbg/night28/wires.js
SYS = {"bl": [750, 749, 741, 739], "bm": [1114, 1120, 1126], "cb": [-652], "rsub": [592], "bp": [-2909], "bp3": [-3026], "mx": [-2925], "cn": [-3037], "r": [2706, 3120, 3119, 3117], "su": [963, 982, 999, 1015], "sl": [1666, 1683, 1704, 1717, 1732, 2418], "b10": [928], "div": [970, 954, 938, 643, 523, 800, 808, 816, 824, 833, 840, 1469, 1481, 1512]}
# pads that carry a command in the factory test mode, by bit
TESTBUS = {2503: 566, 2712: 562, 2777: 573, 2537: 605, 2749: 575, 3095: 570, 3097: 551, 3108: 554}
FOUND = {"ROM": "program", "RAM": "template memory", "ROMT": "template decoder", "IRT": "template register", "CINV": "template register", "manual": "by hand", "edge": "by hand"}
# number and name of the pin in the article of 1987 ("Microprocessor Means and Systems" 5/1987, table 2) for every pad: the order around the die is the order of the pins, 8, 24 and 52 are free and have no pad
PIN = {"ROM out": (4, "TEST0"), "T": (5, "TEST1"), "OSCOUT": (6, "OSCout"), "OSCIN": (7, "OSCin"), "R4": (9, "R3"), "R3": (10, "R2"), "R2": (11, "R1"), "VSS": (12, "Ucc"), "VM": (13, "Ucc0"), "H1": (14, "COM0"), "H2": (15, "COM1"), "R1": (16, ""), "R1 strong": (17, "R0"), "ACL": (18, "CLR"), "B": (19, "INT0"), "BA": (20, "INT1"), "VDD": (21, "GND"), "K1": (22, "D0"), "K2": (23, "D1"), "K3": (25, "D2"), "K4": (26, "D3")}
for o_, p_ in ((0, (30, 29, 28, 27)), (1, (34, 33, 32, 31)), (2, (38, 37, 36, 35)), (3, (42, 41, 40, 39)), (4, (46, 45, 44, 43)), (5, (50, 49, 48, 47)), (6, (55, 54, 53, 51)), (7, (59, 58, 57, 56)), (8, (3, 2, 1, 60))):
    for b_, n_ in enumerate(p_): PIN[f"o{o_}.{b_}"] = (n_, f"O{b_ + 1}{o_}")
def found(t): return FOUND.get(str(t.get("tile")), "photo")
def with_program(d, prog):
    """the same netlist with other bits in the masks of the program memory"""
    pairs = {(a, b): (g, p) for a, b, g, p in json.load(open(os.path.join(P, "chip", "rom_pairs.json")))}; wl = {int(k): int(v["name"][6:]) for k, v in d["nets"].items() if (v.get("name") or "").startswith("ROM_WL")}; wn = {r: n for n, r in wl.items()}
    old = [t for t in d["transistors"] if t.get("tile") == "ROM"]; key = lambda t: (min(t["s"], t["d"]), max(t["s"], t["d"])); X = collections.defaultdict(list); A = []; b = []
    # the grid: a cell stands at x = column + a slight slope, y = row + a slight slope (the photo is turned by a fraction of a degree)
    cols = {k: i for i, k in enumerate(sorted(pairs))}; n = len(cols); M = np.zeros((len(old), n + 1)); N = np.zeros((len(old), 65)); xs = np.array([t["x"] for t in old]); ys = np.array([t["y"] for t in old])
    for i, t in enumerate(old): M[i, cols[key(t)]] = 1; M[i, n] = t["y"] - 5750; N[i, wl[t["g"]]] = 1; N[i, 64] = t["x"] - 4640
    cx = np.linalg.lstsq(M, xs, rcond=None)[0]; cy = np.linalg.lstsq(N, ys, rcond=None)[0]; print("grid of the program memory: largest distance of a real cell from it", round(float(np.abs(M @ cx - xs).max()), 1), round(float(np.abs(N @ cy - ys).max()), 1), "px")
    keep = [t for t in d["transistors"] if t.get("tile") != "ROM"]; tid = min(t["id"] for t in old); cells = []; cnt = collections.Counter(t["g"] for t in old)
    for r in range(64):
        for k in sorted(pairs, key=lambda k: cx[cols[k]]):
            g, p = pairs[k]
            if prog[p << 6 | r] >> g & 1:
                y = cy[r]; x = cx[cols[k]] + cx[n] * (y - 5750); y += cy[64] * (x - 4640); cells.append(dict(id=tid, x=round(float(x), 1), y=round(float(y), 1), type="p", orient="h", g=wn[r], s=k[0], d=k[1], tile="ROM", win=[8, 3, 24], wl=[3, 8])); tid += 1
    ne = collections.Counter(t["g"] for t in cells); nets = json.loads(json.dumps(d["nets"]))
    for n_ in wl: nets[str(n_)]["cap"] = round(nets[str(n_)]["cap"] + 50 * (ne[n_] - cnt[n_]), 1)                          # a cell hangs with 5 x 10 px of gate on its row line
    i0 = next(i for i, t in enumerate(d["transistors"]) if t.get("tile") == "ROM"); T = keep + cells; seen = {t["id"] for t in keep}
    for t in cells:
        while t["id"] in seen: t["id"] += 100000
    return dict(d, transistors=T, nets=nets), len(old), len(cells), dict(x={k: float(cx[i]) for k, i in cols.items()}, y=[float(v) for v in cy[:64]], sx=float(cx[n]), sy=float(cy[64]))
def main(prog, repo):
    raw = bytearray(open(prog, "rb").read()); assert len(raw) == 0x740
    for p in range(29): raw[p << 6 | 63] = 0x80                                              # the 64th place of every page lies outside the way of the step counter; the chip has "jump to place 00" there
    d = json.load(open(SRC, encoding="utf8")); nl, n_old, n_new, grid = with_program(d, raw); T = nl["transistors"]; nets = nl["nets"]; used = {t[k] for t in T for k in "gsd"} | {p["net"] for p in nl["pads"]} | {r[k] for r in nl["resistors"] for k in "ab"}
    import export, names as names_mod, glass, looks; looks.main(repo); names_mod.BLOCKS = glass.blocks(names_mod.BLOCKS)
    web = os.path.join(repo, "web", "data"); os.makedirs(web, exist_ok=True); out = os.path.join(repo, "netlist"); os.makedirs(out, exist_ok=True)
    tmp = os.path.join(os.environ.get("TEMP", "."), "kb_open_netlist.json"); json.dump(nl, open(tmp, "w", encoding="utf8"))
    head, sim = export.main(tmp, os.path.join(web, "netlist.js"), extra=dict(SYS=SYS, TESTBUS=TESTBUS, pairs=json.load(open(os.path.join(P, "chip", "rom_pairs.json"))), grid=grid, build=d["stats"]["build"])); N = names_mod.main(tmp, os.path.join(web, "names.js"), sim, PIN)
    # tables for people and other programs
    lab = {int(k): v for k, v in N.items()}; blocks = names_mod.BLOCKS; ix = sim.c.idx
    def block(t): return next((b[0] for b in blocks if any(r[0] <= t["x"] <= r[2] and r[1] <= t["y"] <= r[3] for r in b[2])), "edge")
    t_ = open(os.path.join(P, "live", "data", "faults.js"), encoding="utf8").read(); FL = json.loads(t_[t_.index("{"):t_.rindex("}") + 1]); kind = base64.b64decode(FL["kind"])[:8479]; at = base64.b64decode(FL["at"])[:8479]          # the fault test: what breaks first without this transistor
    logic = [t for t in T if t.get("tile") != "ROM"]; assert len(logic) == 8479; EFFECT = {0: "nothing", 1: "program", 2: "memory", 3: "picture", 4: "buttons or sound", 6: "twin", 7: "other programs"}; eff = {t["id"]: EFFECT[k] for t, k in zip(logic, kind)}
    f1 = lambda v: f"{v:g}"
    def table(name, head_, rows):
        with open(os.path.join(out, name), "w", encoding="utf-8", newline="") as f: w = csv.writer(f, lineterminator="\n"); w.writerow(head_); w.writerows(rows)
        print(name, len(rows), "rows,", os.path.getsize(os.path.join(out, name)) // 1024, "KB")
    title = {n: (v.get("name") or "") for n, v in ((int(k), v) for k, v in nets.items())}
    table("transistors.csv", ["id", "type", "x", "y", "gate", "source", "drain", "width_px", "length_px", "block", "found", "without_it"], [[t["id"], t["type"], f1(t["x"]), f1(t["y"]), t["g"], t["s"], t["d"], t["wl"][0], t["wl"][1], block(t), found(t), eff.get(t["id"], "program")] for t in T])
    table("silent.csv", ["id", "type", "x", "y", "block", "found"], [[t["id"], t["type"], f1(t["x"]), f1(t["y"]), block(t), found(t)] for t in logic if eff[t["id"]] == "nothing"])
    table("wires.csv", ["net", "mark", "meaning_ru", "capacitance_px2", "switching_time"], [[n, title.get(n, ""), lab.get(ix.get(n, -1), ""), f1(nets.get(str(n), {}).get("cap") or 0), sim.DL.get(n, "")] for n in sorted(used)])
    table("capacitors.csv", ["x", "y", "net", "to", "area_px2"], [[f1(c["x"]), f1(c["y"]), c["g"], c["to"] if c.get("to") in used else "", c["win"][2]] for c in nl["caps"]])
    table("pads.csv", ["number", "name", "x", "y", "net", "pin", "name_1987"], [[p["n"], p["name"], p["x"], p["y"], p["net"], *PIN[p["name"]]] for p in nl["pads"]])
    table("resistors.csv", ["name", "x", "y", "net_a", "net_b", "what_ru"], [[r["name"], r["x"], r["y"], r["a"], r["b"], "тянет ток усилителя кварца: полоска p-кармана, зажатая слоем n+"] for r in nl["resistors"]])
    table("program_cells.csv", ["net_a", "net_b", "bit", "page"], sorted(json.load(open(os.path.join(P, "chip", "rom_pairs.json"))), key=lambda q: (q[3], q[2])))
    json.dump(dict(about="KB1013VK1-2 at transistor level, read from die photographs by Lisin YT. Coordinates: pixels of the 10x photo without the metal. In the program memory stands our own program, not the factory's.", build=d["stats"]["build"], transistors=[{k: t[k] for k in ("id", "type", "x", "y", "g", "s", "d")} | dict(w=t["wl"][0], l=t["wl"][1], found=found(t)) for t in T], pads=[p | dict(pin=PIN[p["name"]][0], name_1987=PIN[p["name"]][1]) for p in nl["pads"]], resistors=nl["resistors"], capacitors=[dict(x=c["x"], y=c["y"], g=c["g"], to=c["to"] if c.get("to") in used else None, area=c["win"][2]) for c in nl["caps"]], rails=dict(VDD=[n for n in used if title.get(n) == "VDD"], VSS=[n for n in used if title.get(n) == "VSS"]), marks={str(n): title[n] for n in sorted(used) if title.get(n) and title[n] not in ("VDD", "VSS")}, program_cells=json.load(open(os.path.join(P, "chip", "rom_pairs.json"))), registers=SYS), open(os.path.join(out, "chip.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, separators=(",", ":"))
    # what the page says about the program and the tests
    A = json.load(open(os.path.join(repo, "program", "about.json"), encoding="utf8")) if os.path.exists(os.path.join(repo, "program", "about.json")) else dict(title="проба", note="", notes={}, show=[]); cell = lambda k: int(k.split(".")[0]) << 4 | int(k.split(".")[1], 16); js = lambda n, v: open(os.path.join(web, n), "w", encoding="utf-8", newline="\n").write(v)
    H = head["reg"]; D_ = [t for t in logic]; ids = {t["id"]: i for i, t in enumerate(logic)}
    def key_of(name):                                        # the n key that pulls a display pad down (its loss is seen at once), by the name of the figure
        o, b = name.split(".o")[1].split("."); net = next(p["net"] for p in nl["pads"] if p["name"] == f"o{o}.{b}"); return [ids[t["id"]] for t in logic if net in (t["s"], t["d"]) and t["type"] == "p"][:1]
    def ram_key(k, bit, ty="n"): q = H["ram"][H["ramkey"].index(cell(k))][bit]; net = int(sim.c.net[q]); return [ids[t["id"]] for t in logic if t.get("tile") == "RAM" and net in (t["s"], t["d"]) and t["type"] == ty][:1]
    show = [[n, key_of(w) if w.startswith("H") else ram_key(w.split(":")[0], int(w.split(":")[1]), *w.split(":")[2:]) if ":" in w else [int(w)], tip] for n, w, tip in A.get("show", [])]
    js("faults.js", "window.FAULTS=" + json.dumps(dict(kind=base64.b64encode(kind).decode(), at=base64.b64encode(at).decode(), sum=FL["sum"], n=FL["n"], show=show), ensure_ascii=False, separators=(",", ":")) + ";\n")
    js("program.js", "window.PROGRAM=" + json.dumps(dict(title=A["title"], note=A["note"], notes={str(cell(k)): v for k, v in A["notes"].items()}), ensure_ascii=False, separators=(",", ":")) + ";\n")
    js("proof.js", 'window.PROOF=' + json.dumps("<b>Проверка.</b> Более ранние версии схемы выполнили 77,6 млн команд заводской программы и 864 тыс. команд 504 случайных программ. Опубликованная версия, которая работает на этой странице, выполнила 1,1 млн команд заводской программы и 259 тыс. команд 138 случайных программ. Состояние схемы сравнивалось с эталонной моделью процессора, расхождений нет. Ошибок это не исключает. Подробнее: <a href=\"https://github.com/fedor655/kb1013vk1-2/blob/main/docs/verification.md\">«Проверка»</a>, <a href=\"https://github.com/fedor655/kb1013vk1-2/blob/main/docs/limits.md\">«Погрешности и ограничения»</a>.", ensure_ascii=False) + ";\n")
    print("cells of the program memory:", n_old, "->", n_new, "| transistors", len(T), "| found:", dict(collections.Counter(found(t) for t in T)), "| chip.json", os.path.getsize(os.path.join(out, "chip.json")) // 1024, "KB"); os.remove(tmp)
if __name__ == "__main__": main(sys.argv[1], sys.argv[2])
