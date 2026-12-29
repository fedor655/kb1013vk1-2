p = r"D:/kb1013vk1-2/tools/extract.py"
s = open(p, encoding="utf-8").read()
a = '''        vert = isinstance(up, int) and isinstance(dn, int) and up != dn
        horz = isinstance(lf, int) and isinstance(rt, int) and lf != rt
'''
b = '''        vert = isinstance(up, int) and isinstance(dn, int) and up != dn
        horz = isinstance(lf, int) and isinstance(rt, int) and lf != rt
        vert0, horz0 = vert, horz
'''
assert a in s; s = s.replace(a, b, 1)
a = '''        if vert:
            s, dd, orient = up, dn, "v"
        elif horz:
            s, dd, orient = lf, rt, "h"
        else:
            problems.append(f"gate #{w['id']} at ({w['cx']:.0f},{w['cy']:.0f}): no diffusion pair (up={up} dn={dn} lf={lf} rt={rt})")
            continue
'''
b = '''        if vert:
            s, dd, orient = up, dn, "v"
        elif horz:
            s, dd, orient = lf, rt, "h"
        else:
            problems.append(f"gate #{w['id']} at ({w['cx']:.0f},{w['cy']:.0f}): no diffusion pair (up={up} dn={dn} lf={lf} rt={rt})")
            failed_gates.append([round(w["cx"], 1), round(w["cy"], 1), w["x0"], w["y0"], w["x1"], w["y1"],
                                 [v if isinstance(v, (int, str)) or v is None else str(v) for v in (up, dn, lf, rt)], g or 0])
            continue
        # the other orientation, when it also has two distinct diffusion pieces (decided globally later)
        alt = [lf, rt] if (orient == "v" and horz0) else ([up, dn] if (orient == "h" and vert0) else None)
'''
assert a in s; s = s.replace(a, b, 1)
a = '''        transistors.append(dict(id=w["id"], x=w["cx"], y=w["cy"], type=ttype, orient=orient, g=("M", g) if g else None,
                                s=("D", s), d=("D", dd)))
'''
b = '''        transistors.append(dict(id=w["id"], x=w["cx"], y=w["cy"], type=ttype, orient=orient, g=("M", g) if g else None,
                                s=("D", s), d=("D", dd), alt=alt))
'''
assert a in s; s = s.replace(a, b, 1)
a = '''                       el=[list(t[k]) if t[k] else None for k in ("g", "s", "d")]))
'''
b = '''                       el=[list(t[k]) if t[k] else None for k in ("g", "s", "d")],
                       alt=[["D", int(v)] for v in t["alt"]] if t.get("alt") else None))
'''
assert a in s; s = s.replace(a, b, 1)
# failed gate list initialised next to the other lists, saved in the netlist json
import re
i = s.index("transistors = []") if "transistors = []" in s else s.index("transistors, contacts")
s = s[:i] + "failed_gates = []\n" + s[i:]
open(p, "w", encoding="utf-8").write(s); print("patched")
s = open(p, encoding="utf-8").read()
a = "problems=problems, ghost=[[int(a), int(b), round(x, 1), round(y, 1)] for a, b, x, y in ghost_unions]), open("
b = "problems=problems, failed_gates=failed_gates, ghost=[[int(a), int(b), round(x, 1), round(y, 1)] for a, b, x, y in ghost_unions]), open("
assert a in s; s = s.replace(a, b, 1)
open(p, "w", encoding="utf-8").write(s); print("patched json")
