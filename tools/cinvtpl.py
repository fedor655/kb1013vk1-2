"""cinvtpl.py: the complement inverters of the instruction-decoder rows (the column at x ~6220-6345 over the ROM),
rebuilt from a template.

Overrides key "cinv": {"cells": [[y_in, y_out, left], ...]}
  y_in  = y (at x ~6270) of the input row: the "global" row that carries an X line of the instruction register
          (X = NOT byte bit) on to the right-hand PLA;
  y_out = y of the output row: the "local" row, NOT input, used only inside the decoder matrix;
  left  = 0 if the output row must not be tied left of the column (row r11: left of x ~6230 it is the VSS rail
          that feeds the column's n+ strip).

One cell (read from the photos; ten cells for decoder rows r0..r19; the cells of rows r10/r11 and r18/r19 are
upside down: keys under the even row, pads on the odd row):
    n key at (XN, y_in): gate = input row, source = the vertical n+ VSS strip (x ~6222, joined to row r11's left
        part by a pad at (6222, 4465)), drain = an L-shaped n+ tail to the pad (XPL, y_out) on the output row
    p key at (XP, y_in): gate = input row, source = the vertical p+ VDD strip (x ~6342, part of bus 3574),
        drain = an L-shaped p+ tail to the pad (XPR, y_out) on the output row
The extraction read most key windows as contacts (input row - tail), so through the tails and the pads it merged
input and output rows; it missed all n keys.  Inside the cell boxes the extracted devices are dropped and the
contact / pad edges ignored; the two devices of each cell are added with template nodes tied to the rows' metal
left and right of the column (this also bridges the row breaks the extraction made inside the column) and to the
two strips."""

XN, XP = 6233, 6328              # n / p key windows
XVSS, XVDD = 6222, 6342          # the n+ VSS strip and the p+ VDD strip
XL, XM, XR = 6190, 6290, 6352    # metal tie points: left of the column, between the pads, right of the column
BOX_X = (6227, 6336)             # cell boxes (the strips themselves stay outside)


def tie_cinv(g, elem_at, problems, TR, cfg, kind=3):
    cells = cfg["cells"]
    boxes = []
    for yi, yo, *_ in cells:
        boxes.append((BOX_X[0], min(yi, yo) - 9, BOX_X[1], max(yi, yo) + 9))

    def inside(x, y):
        return any(a <= x <= c and b <= y <= d for a, b, c, d in boxes)
    n0 = len(TR)
    TR[:] = [t for t in TR if t[7] in ("ROM", "ROMT", "IRT", "manual") or not inside(t[0], t[1])]
    dropped = n0 - len(TR)
    for b, (yi, yo, *rest) in enumerate(cells):
        left = rest[0] if rest else 1
        ties = {"IN": [("M", XL, yi), ("M", XR, yi)],
                "OUT": ([("M", XL, yo)] if left else []) + [("M", XM, yo), ("M", XR, yo)],
                "VSS": [("D", XVSS, yi)],
                "VDD": [("D", XVDD, yi)]}
        for nm, pts in ties.items():
            for L, x, y in pts:
                e = elem_at(L, x, y)
                if e is None:
                    problems.append(f"cinv cell {b}: no {L} piece for {nm} at ({x},{y})")
                    continue
                g.edge(("CINV", b, nm), e, kind, x, y)
        key = lambda nm: g.node(("CINV", b, nm))
        TR.append([XN, yi, "n", "h", key("IN"), key("VSS"), key("OUT"), "CINV"])
        TR.append([XP, yi, "p", "h", key("IN"), key("VDD"), key("OUT"), "CINV"])
    problems.append(f"info: decoder complement inverters: {dropped} extracted transistors dropped, "
                    f"{2 * len(cells)} template devices")
    return inside
