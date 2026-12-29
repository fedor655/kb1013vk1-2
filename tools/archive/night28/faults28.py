"""faults28.py : the map of the fault test for build t114n: the 11 new transistors, and the last keys at the pads that the earlier test could not judge because it looked at the wires in front of them
(padfault.js; H1 / H2 with a true middle level).  live/data/faults.js of build t114m -> t114n"""
import json, base64, collections, os, sys
import numpy as np
P = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); f = os.path.join(P, "live", "data", "faults.js"); s = open(sys.argv[1] if len(sys.argv) > 1 else f, encoding="utf8").read(); j = json.loads(s[s.index("{"):s.rindex("}") + 1])
k = np.frombuffer(base64.b64decode(j["kind"]), np.uint8).copy(); a = np.frombuffer(base64.b64decode(j["at"]), np.uint8).copy(); assert len(k) == 14688
T = [t for t in json.load(open(os.path.join(P, "chip", "chip_netlist_t114n_prom.json"), encoding="utf8"))["transistors"] if t.get("tile") != "ROM"]; assert len(T) == 8475
at = lambda n: max(1, round(8 * np.log2(max(1, n)))); sound, early = int(a[4459]), at(300)
new_k, new_a = np.zeros(11, np.uint8), np.zeros(11, np.uint8); k = np.concatenate([k[:8464], new_k, k[8464:]]); a = np.concatenate([a[:8464], new_a, a[8464:]])
def put(l, kind, when=0):
    for i in l: print(f"{i} {T[i]['type']}({T[i]['x']:g},{T[i]['y']:g}): {k[i]} -> {kind}"); assert k[i] == 0; k[i] = kind; a[i] = when
put([5193, 5195], 1, 1)                                              # the quartz amplifier: without it no clock at all
put([4318, 5206, 5207, 5209, 5220, 5223, 5512], 3, early)             # a display pad, the keys of H1 and H2
put([4929, 4939], 4, early); put([5120, 5202, 5636, 8464, 8465, 8466], 4, sound)          # rows of the buttons; sound pads R1 (both) and R2
put([5210, 5211, 5221, 5222, 5653, 5654, 8467, 8468, 5652, 5224, 8470, 8471], 6)          # p and n half of the same switch: one goes on without the other
put([8472, 8473, 8474], 7)                                            # pull-ups of BA and B, pull-down of the reset: the game does not need them
n = np.bincount(k[:8475], minlength=8); j["sum"] = [int(n[0] + n[6]), int(n[1]), int(n[2]), int(n[3]), int(n[4]), int(n[6]), int(n[7])]; j["n"] = 8475; rom = np.bincount(k[8475:], minlength=8); assert n[5] == 0 and rom.sum() == 6224; j["kind"] = base64.b64encode(k.tobytes()).decode(); j["at"] = base64.b64encode(a.tobytes()).decode()
open(f, "w", encoding="utf8", newline="\n").write("window.FAULTS=" + json.dumps(j, ensure_ascii=False, separators=(",", ":")) + ";\n"); print("sum", j["sum"], "noticed", sum(j["sum"][1:5]) + j["sum"][6], f"{(sum(j['sum'][1:5]) + j['sum'][6]) / 84.75:.1f} %", "twins", n[6], f"{n[6] / 84.75:.1f} %", "silent", n[0], f"{n[0] / 84.75:.1f} %")
