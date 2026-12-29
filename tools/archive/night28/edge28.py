"""edge28.py netlist_t114m_prom.json out.json : the parts at the edge of the die that the extraction had thrown away ("a big opening is not a window")
11 transistors at the pads (push-pull keys of the sound output, the middle level of H2, pull-ups of BA and B, pull-down of the reset input, the feedback pair of the
quartz amplifier), 58 load capacitors of the display lines, the two resistors of the quartz amplifier, true sizes of three keys of H1, the table of the 57 pads.
Places and sizes are in pixels of the photo without the metal; the wires were read from the net maps of the same build (night28/README.md)."""
import json, os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
nl = json.load(open(sys.argv[1], encoding="utf8")); T, C, NETS = nl["transistors"], nl["caps"], nl["nets"]
VDD, VSS, VSS2, SND, R1, VM, H2, G2IN, G2OUT, G2N, OSCI, OSCO, BA, B, ACL = 95, 90, 97, 2706, 3070, 3126, 3135, 3017, 3014, 3133, 3112, 3113, 2432, 2435, 2694
def dev(x, y, ty=None): t = min((t for t in T if ty is None or t["type"] == ty), key=lambda t: math.hypot(t["x"] - x, t["y"] - y)); assert math.hypot(t["x"] - x, t["y"] - y) < 4, (x, y); return t
# the numbers above must still mean the same wires
assert dev(9229.5, 6584.5)["g"] == SND and R1 in (dev(9229.5, 6584.5)["s"], dev(9229.5, 6584.5)["d"]); assert dev(4154, 6708)["g"] == OSCI and dev(4154, 6708)["s"] == OSCO; assert dev(9132, 5417)["g"] == ACL and dev(9097.5, 3984)["g"] == BA and dev(9096.5, 4052.5)["g"] == B
assert dev(7502.5, 6942.5)["g"] == G2IN and dev(7502.5, 6942.5)["d"] == G2N and dev(7468, 6942.5)["g"] == G2OUT and H2 in (dev(7320, 7038)["s"], dev(7320, 7038)["d"]) and VM in (dev(7240, 7036.5)["s"], dev(7240, 7036.5)["d"])
new = max(int(k) for k in NETS) + 1; PAD25, WELL2 = new, new + 1; NETS[str(PAD25)] = dict(name="PAD_SOUND_STRONG", port=True, cap=9000.0); NETS[str(WELL2)] = dict(name=None, port=False, cap=1500.0)
tid = max(t["id"] for t in T) + 1; add = []
def tr(x, y, ty, g, s, d, W, L, box, why):
    global tid
    t = dict(id=tid, x=x, y=y, type=ty, orient="h", g=g, s=s, d=d, tile="edge", win=[box[2] - box[0], box[3] - box[1], round(W * L)], wl=[W, L], note=why); tid += 1; add.append(t); T.append(t)
tr(9178, 6120, "p", SND, VDD, PAD25, 877, 10, (9050, 5978, 9310, 6270), "strong sound output, p key with a meander gate")
tr(9211, 5842, "n", SND, VSS, PAD25, 449, 7, (9150, 5794, 9272, 5891), "strong sound output, n key with a meander gate")
tr(9071, 6443, "p", SND, VDD, R1, 345, 11, (9057, 6326, 9086, 6560), "sound output, p key with a meander gate")
tr(7780, 7015, "n", G2IN, VM, WELL2, 314, 7, (7743, 6950, 7817, 7079), "middle level to H2, first of the two keys in series")
tr(7784, 7050, "n", G2OUT, WELL2, H2, 258, 7, (7728, 6964, 7839, 7103), "middle level to H2, second key; the node between them is also the well")
tr(7538, 6966, "n", G2N, VSS2, WELL2, 7, 5, (7535, 6963, 7541, 6970), "takes the well of these two keys down together with H2")
tr(4100, 6818, "n", VDD, OSCO, OSCI, 6, 1985, (3943, 6756, 4262, 6882), "always open: feedback of the quartz amplifier, n half")
tr(4496, 6792, "p", VSS, OSCO, OSCI, 6, 1731, (4321, 6730, 4673, 6855), "always open: feedback of the quartz amplifier, p half")
tr(9198, 3336, "p", VSS, VDD, BA, 6, 1431, (9041, 3278, 9355, 3394), "always open: pull-up of the input BA")
tr(9198, 3632, "p", VSS, VDD, B, 6, 1316, (9041, 3562, 9354, 3702), "always open: pull-up of the input B")
tr(9247, 4898, "n", VDD, VSS, ACL, 6, 228, (9245, 4784, 9250, 5012), "always open: pull-down of the reset input (two more lengths of this channel are bridged by metal)")
# H1: the node between the two middle-level keys is the well (contact (6850,7120)); true sizes of the three keys drawn by hand earlier
mid, well = dev(6906, 7000, "n")["d"], dev(6689, 6962.5, "n")["d"]; assert dev(6931, 7000, "n")["s"] == mid
for t in T:
    for k in "sgd":
        if t[k] == well: t[k] = mid
NETS.pop(str(well), None)
for x, y, W, L, box in ((6906, 7000, 212, 7, (6863, 6910, 6912, 7080)), (6931, 7000, 256, 7, (6866, 6910, 6936, 7104)), (6655, 7110, 179, 7, (6590, 7070, 6706, 7122))): t = dev(x, y, "n"); t["wl"] = [W, L]; t["win"] = [box[2] - box[0], box[3] - box[1], W * L]
caps = json.load(open(os.path.join(HERE, "newcaps.json"))); C += caps
def grow(n, a):
    v = NETS.setdefault(str(n), dict(name=None, port=False)); v["cap"] = round(v.get("cap", 0) + a, 1)
for t in add: grow(t["g"], (t["wl"][0] + 2) * (t["wl"][1] + 2))
for c in caps: grow(c["g"], c["win"][2] * 1.3)
nl["resistors"] = [dict(name="RP", a=VDD, b=3114, x=4500, y=6905, kind="p-well strip pinched by n+", why="limits the current of the p half of the quartz amplifier"), dict(name="RN", a=VSS, b=3116, x=3690, y=6698, kind="p-well strip pinched by n+", why="limits the current of the n half of the quartz amplifier")]
# the pads, clockwise from the upper left corner; seg o.b = display output, group o, bit b
seg = {k: v for k, v in json.load(open(os.path.join(HERE, "..", "..", "..", "live", "pads.json"), encoding="utf8"))["segments"].items()}
def common(k): p, q = seg[k]; a, b = dev(*map(float, p.split(",")), "p"), dev(*q, "n"); return ({a["s"], a["d"]} & {b["s"], b["d"]}).pop()
g = lambda x, y, ty=None: dev(x, y, ty)["g"]; both = lambda p, n: ({dev(*p, "p")["s"], dev(*p, "p")["d"]} & {dev(*n, "n")["s"], dev(*n, "n")["d"]}).pop()
L = [("o4.3", 2596, 693), ("o3.0", 2889, 694), ("o3.1", 3277, 700), ("o3.2", 3557, 700), ("o3.3", 3946, 702), ("o2.0", 4228, 701), ("o2.1", 4615, 700), ("o2.2", 4900, 702), ("o2.3", 5294, 704), ("o1.0", 5572, 705), ("o1.1", 5966, 708), ("o1.2", 6245, 708), ("o1.3", 8408, 718), ("o0.0", 8739, 719), ("o0.1", 9072, 720), ("o0.2", 9268, 1118), ("o0.3", 9266, 1462),
     ("K4", 9264, 1948, g(8986.5, 2678.5)), ("K3", 9261, 2234, g(8986.5, 2793)), ("K2", 9260, 2515, g(9020.5, 2937)), ("K1", 9260, 2803, g(9031.5, 3005.5)), ("VDD", 9250, 3140, VDD), ("BA", 9288, 3512, BA), ("B", 9257, 3814, B), ("ACL", 9237, 5249, ACL), ("R1 strong", 9242, 6060, PAD25), ("R1", 9248, 6452, R1), ("H2", 8011, 7109, H2), ("H1", 7060, 7078, both((6468, 7051), (6655, 7110))), ("VM", 6122, 7094, VM), ("VSS", 5858, 7094, VSS),
     ("R2", 5561, 7080, both((5705, 6748), (5726, 6857))), ("R3", 5288, 7077, both((5326.5, 6727), (5341, 6848))), ("R4", 4965, 7090, both((4948.5, 6703), (4948, 6820))), ("OSCIN", 4637, 7090, OSCI), ("OSCOUT", 4338, 7090, OSCO), ("T", 3960, 7088, 3106), ("ROM out", 3618, 7087, 3105),
     ("o8.0", 3168, 7077), ("o8.1", 2798, 7076), ("o8.2", 2426, 7075), ("o8.3", 1150, 6572), ("o7.0", 1152, 6191), ("o7.1", 1152, 5810), ("o7.2", 1150, 5430), ("o7.3", 1150, 5046), ("o6.0", 1160, 4116), ("o6.1", 1155, 3800), ("o6.2", 1155, 3530), ("o6.3", 1155, 3190), ("o5.0", 1160, 2950), ("o5.1", 1160, 2620), ("o5.2", 1184, 2354), ("o5.3", 1186, 2034), ("o4.0", 1164, 1778), ("o4.1", 1166, 1436), ("o4.2", 1172, 1184)]
assert 3106 in (dev(3620.5, 6797, "p")["s"], dev(3620.5, 6797, "p")["d"]) and 3105 in (dev(3594, 6797, "p")["s"], dev(3594, 6797, "p")["d"])
nl["pads"] = [dict(n=i + 1, name=p[0], x=p[1], y=p[2], net=p[3] if len(p) > 3 else common(p[0][1:])) for i, p in enumerate(L)]; assert len(nl["pads"]) == 57 and len({p["net"] for p in nl["pads"]}) == 57
nl["stats"] = dict(transistors=len(T), n=sum(t["type"] == "n" for t in T), p=sum(t["type"] == "p" for t in T), caps=len(C), build="t114n"); json.dump(nl, open(sys.argv[2], "w", encoding="utf8"))
nets = {t[k] for t in T for k in "gsd"}; print("transistors", len(T), "added", len(add), "caps", len(C), "wires with transistors", len(nets), "pads", len(nl["pads"]))
