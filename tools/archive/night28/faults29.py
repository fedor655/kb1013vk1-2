"""faults29.py : the map of the fault test for build t114o: the four pull-downs of the key inputs (edge29.py, pullk.js).  live/data/faults.js of build t114n -> t114o"""
import json, base64, os
import numpy as np
P = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); f = os.path.join(P, "live", "data", "faults.js"); s = open(f, encoding="utf8").read(); j = json.loads(s[s.index("{"):s.rindex("}") + 1]); assert j["n"] == 8475
k = np.frombuffer(base64.b64decode(j["kind"]), np.uint8); a = np.frombuffer(base64.b64decode(j["at"]), np.uint8); at = max(1, round(8 * np.log2(300)))
T = [t for t in json.load(open(os.path.join(P, "chip", "chip_netlist_t114o_prom.json"), encoding="utf8"))["transistors"] if t.get("tile") != "ROM"]; assert len(T) == 8479 and all("pull-down of the key input" in t["note"] for t in T[8475:])
k = np.concatenate([k[:8475], np.full(4, 4, np.uint8), k[8475:]]); a = np.concatenate([a[:8475], np.full(4, at, np.uint8), a[8475:]]); n = np.bincount(k[:8479], minlength=8)
j.update(sum=[int(n[0] + n[6]), int(n[1]), int(n[2]), int(n[3]), int(n[4]), int(n[6]), int(n[7])], n=8479, kind=base64.b64encode(k.tobytes()).decode(), at=base64.b64encode(a.tobytes()).decode())
open(f, "w", encoding="utf8", newline="\n").write("window.FAULTS=" + json.dumps(j, ensure_ascii=False, separators=(",", ":")) + ";\n"); g = 8479 - n[0] - n[6]; print("noticed", g, f"{g / 84.79:.1f} %", "twins", n[6], f"{n[6] / 84.79:.1f} %", "silent", n[0], f"{n[0] / 84.79:.1f} %")
