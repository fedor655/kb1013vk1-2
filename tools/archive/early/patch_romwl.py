"""patch_romwl.py <egraph.py> : wire romtpl.py (ROM word lines as template nets) into egraph.py"""
import sys
fn = sys.argv[1]
s = open(fn, encoding="utf-8").read()

old1 = '''    sub_cuts = [list(c_) for c_ in G_.get("sub_cuts", [])]
    clear_fn = None
    if G_.get("ram"):
        sys.path.insert(0, HERE)
        import ramtpl
        sub_cuts += ramtpl.ram_cuts(G_["ram"])
        clear_fn = ramtpl.metal_clear
    make_subpieces(work, tiles, MARGIN, sub_cuts, clear_fn)
'''
new1 = '''    sub_cuts = [list(c_) for c_ in G_.get("sub_cuts", [])]
    clears = []
    if G_.get("ram"):
        sys.path.insert(0, HERE)
        import ramtpl
        sub_cuts += ramtpl.ram_cuts(G_["ram"])
        clears.append(ramtpl.metal_clear)
    # ROM word lines rebuilt as template nets (romtpl.py): the array's word-line metal is dropped
    rom_frame = None
    if G_.get("rom") and G_["rom"].get("wl_template", True):
        sys.path.insert(0, HERE)
        import romtpl
        rom_frame = romtpl.RomFrame(os.path.dirname(HERE), G_["rom"])
        clears.append(rom_frame.metal_clear)
    clear_fn = None
    if clears:
        def clear_fn(gx0, gy0, h, w):
            m = clears[0](gx0, gy0, h, w)
            for f in clears[1:]: m = m | f(gx0, gy0, h, w)
            return m
    make_subpieces(work, tiles, MARGIN, sub_cuts, clear_fn)
'''
assert old1 in s, "old1"; s = s.replace(old1, new1, 1)

old2 = '''            for r in range(R):
                if not bits[r, c]: continue
                x, y = cross[r][c]
                gk = None
                for kk in (0, 3, -3, 6, -6, 9, -9):
                    for j in (0, 2, -2):
                        gk = gk or elem_at("M", x + kk * uy + j * ux, y - kk * ux + j * uy)
                if gk is None: problems.append(f"rom ({r},{c}) at ({x:.0f},{y:.0f}): no word-line metal")
                TR.append([round(x, 1), round(y, 1), rom.get("type", "p"), "v",
                           g.node(gk) if gk else -1, g.node(("ROM", c, seg)), g.node(("ROM", c, seg + 1)), "ROM"])
                seg += 1
'''
new2 = '''            for r in range(R):
                if not bits[r, c]: continue
                x, y = cross[r][c]
                if rom_frame is not None:
                    gk = ("ROM", "WL", r)
                else:
                    gk = None
                    for kk in (0, 3, -3, 6, -6, 9, -9):
                        for j in (0, 2, -2):
                            gk = gk or elem_at("M", x + kk * uy + j * ux, y - kk * ux + j * uy)
                    if gk is None: problems.append(f"rom ({r},{c}) at ({x:.0f},{y:.0f}): no word-line metal")
                TR.append([round(x, 1), round(y, 1), rom.get("type", "p"), "v",
                           g.node(gk) if gk else -1, g.node(("ROM", c, seg)), g.node(("ROM", c, seg + 1)), "ROM"])
                seg += 1
'''
assert old2 in s, "old2"; s = s.replace(old2, new2, 1)

old3 = '''            if bot: g.edge(("ROM", c, seg), bot, 4, xb, yb + pad)
            else: problems.append(f"rom chain {c}: no diffusion below the array at ({xb:.0f},{yb:.0f})")
'''
new3 = old3 + '''        if rom_frame is not None:
            romtpl.tie_wordlines(rom_frame, g, elem_at, problems)
'''
assert old3 in s, "old3"; s = s.replace(old3, new3, 1)

old4 = '''        if ram_inside is not None and kd in (0, 1, 5) and ram_inside(x, y):
            removed[i] = True
            continue
'''
new4 = old4 + '''        if rom_frame is not None and kd in (0, 1, 5, 7) and rom_frame.inside(x, y):
            removed[i] = True
            continue
'''
assert old4 in s, "old4"; s = s.replace(old4, new4, 1)
open(fn, "w", encoding="utf-8").write(s)
print("patched")
