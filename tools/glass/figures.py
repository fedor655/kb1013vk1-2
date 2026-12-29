"""figures.py : the characters and the coloured print of the glass for "Лови кристалл" (catch the crystal).  All of it is drawn here, in numbers, with the pens of inkkit.py.

The scene is a small chip laboratory.  Four belts bring crystals from four machines (a hopper, a furnace, a radio tube, a mill) to the middle.  There stands the robot assistant: his trunk
is a chip in its package, before one eye he has a jeweller's glass, on the head a plaster, on the feet boots that are too big; his limbs are ribbed hoses, shoulders and wrists are balls.  He
catches with a colander.  What he misses bursts on the floor, a mouse grabs a splinter and runs.  In the hatch sits a cat in a white coat; his arm comes round the frame and rings a bell.
A whole crystal is one closed black body with light facets, only a broken one is cut through: in the star of the burst and in the three icons that count the misses.

    S      name -> operations of inkkit: 45 figures.  Any two of them are at least 5 units apart, so a real glass could be etched like this (no two electrodes cross).
    PRINT  [(ink, operations)]: "green" is what stands still (machines, shelves, hatch, floor, plants), "red" what moves or glows (belts, valve, flame, lamps, gears, shutter).  There is no black in
           it: what is black on this glass is alive.  At least 6 units away from every figure.

python -X utf8 figures.py : writes figures.json, checks the boxes of layout.json and all distances.   build_art.py turns everything into art.js."""
import math, re, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from inkkit import *
from inkkit import _ell

# ================================================================ more pens: outlines are lists of points, fill / hole / pen / gap make operations of them
def P(d, step=3.0):
    """SVG-like path (absolute M L H V C S Q Z) -> list of points"""
    tok = re.findall(r"[MLHVCSQZ]|-?\d*\.?\d+", d); i = 0; out = []; cur = (0, 0); c2 = None; cmd = None
    def num():
        nonlocal i
        i += 1; return float(tok[i - 1])
    def bez(ps):
        L = sum(math.dist(a, b) for a, b in zip(ps, ps[1:])); k = max(3, int(L / step))
        for j in range(1, k + 1):
            t = j / k; q = [tuple(p) for p in ps]
            while len(q) > 1: q = [((1 - t) * a[0] + t * b[0], (1 - t) * a[1] + t * b[1]) for a, b in zip(q, q[1:])]
            out.append(q[0])
    while i < len(tok):
        if tok[i].isalpha(): cmd = tok[i]; i += 1
        if cmd == "Z": continue
        if cmd == "M": cur = (num(), num()); out.append(cur); cmd = "L"; c2 = None; continue
        if cmd == "L": cur = (num(), num()); out.append(cur); c2 = None
        elif cmd == "H": cur = (num(), cur[1]); out.append(cur); c2 = None
        elif cmd == "V": cur = (cur[0], num()); out.append(cur); c2 = None
        elif cmd == "C": a, b, c = (num(), num()), (num(), num()), (num(), num()); bez([cur, a, b, c]); c2 = b; cur = c
        elif cmd == "S": a = cur if c2 is None else (2 * cur[0] - c2[0], 2 * cur[1] - c2[1]); b, c = (num(), num()), (num(), num()); bez([cur, a, b, c]); c2 = b; cur = c
        elif cmd == "Q": a, b = (num(), num()), (num(), num()); bez([cur, a, b]); cur = b; c2 = None
    return out
def R(pts, r=8):
    """closed polygon with round corners; a point may bring its own radius: (x, y, r)"""
    n = len(pts); out = []
    for i in range(n):
        A, B, C = pts[i - 1], pts[i], pts[(i + 1) % n]; q = B[2] if len(B) > 2 else r
        a, c = math.dist(A[:2], B[:2]), math.dist(C[:2], B[:2]); u, v = ((A[0] - B[0]) / a, (A[1] - B[1]) / a), ((C[0] - B[0]) / c, (C[1] - B[1]) / c)
        ph = math.acos(max(-1, min(1, u[0] * v[0] + u[1] * v[1])))
        if q <= 0 or ph > math.pi - .02: out.append((B[0], B[1])); continue
        t = min(q / math.tan(ph / 2), .5 * a, .5 * c); q = t * math.tan(ph / 2); m = math.hypot(u[0] + v[0], u[1] + v[1]); d = q / math.sin(ph / 2); o = (B[0] + (u[0] + v[0]) / m * d, B[1] + (u[1] + v[1]) / m * d)
        a0 = math.atan2(B[1] + u[1] * t - o[1], B[0] + u[0] * t - o[0]); a1 = math.atan2(B[1] + v[1] * t - o[1], B[0] + v[0] * t - o[0]); da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi; k = max(2, int(abs(da) * q / 2.5) + 1)
        out += [(o[0] + q * math.cos(a0 + da * j / k), o[1] + q * math.sin(a0 + da * j / k)) for j in range(k + 1)]
    return out
def squircle(cx, cy, a, b, n=4, rot=0, taper=0, m=72):
    """between an ellipse (n = 2) and a box (n large); taper > 0: wider below"""
    r = math.radians(rot); out = []
    for j in range(m):
        t = 2 * math.pi * j / m; c, s = math.cos(t), math.sin(t); x = a * math.copysign(abs(c) ** (2 / n), c); y = b * math.copysign(abs(s) ** (2 / n), s); x *= 1 + taper * y / b
        out.append((cx + x * math.cos(r) - y * math.sin(r), cy + x * math.sin(r) + y * math.cos(r)))
    return out
def ell(cx, cy, rx, ry, rot=0): return _ell(cx, cy, rx, ry, rot)
def rot(p, a, about): r = math.radians(a); c, s = math.cos(r), math.sin(r); return [((x - about[0]) * c - (y - about[1]) * s + about[0], (x - about[0]) * s + (y - about[1]) * c + about[1]) for x, y in p]
def arc(cx, cy, r, a0, a1, m=18, ry=None): return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / m)), cy + (ry or r) * math.sin(math.radians(a0 + (a1 - a0) * i / m))) for i in range(m + 1)]
def sm(pts): return spline(pts, False)
def trail(p, closed=False):                                  # the area of a line (x, y, width): long smooth pieces are one polygon, round ends and corners get a disc
    p = [q for i, q in enumerate(p) if i == 0 or math.dist(q[:2], p[i - 1][:2]) > 1e-3]
    if closed and math.dist(p[0][:2], p[-1][:2]) <= 1e-3: p.pop()
    n = len(p); m = n if closed else n - 1; nx = lambda i: (i + 1) % n
    if n < 2: return [ell(p[0][0], p[0][1], p[0][2] / 2, p[0][2] / 2)]
    N = []
    for i in range(m): a, b = p[i], p[nx(i)]; d = math.dist(a[:2], b[:2]); N.append(((a[1] - b[1]) / d, (b[0] - a[0]) / d, d))
    V = []                                                    # normal at every point; None = a corner or an end
    for i in range(n):
        if not closed and i in (0, n - 1): V.append(None); continue
        a, b = N[i - 1], N[i]; c = a[0] * b[0] + a[1] * b[1]
        V.append(None if c < .9 or min(a[2], b[2]) < p[i][2] * .55 * math.sqrt(max(0, 2 - 2 * c)) else ((a[0] + b[0]) / (1 + c), (a[1] + b[1]) / (1 + c)))
    out = [ell(x, y, w / 2, w / 2)[::2] for (x, y, w), v in zip(p, V) if v is None]; side = lambda i, v, k: (p[i][0] + k * v[0] * p[i][2] / 2, p[i][1] + k * v[1] * p[i][2] / 2)
    if closed and None not in V: l, r = [side(i, V[i], 1) for i in range(n)], [side(i, V[i], -1) for i in range(n)]; return [l + l[:1] + r[:1] + r[:0:-1] + r[:1]]
    first = next((i for i in range(n) if V[i] is None), 0); i = first; done = 0
    while done < m:
        l, r = [side(i, N[i], 1)], [side(i, N[i], -1)]
        while True:
            j = nx(i); v = V[j] or N[i]; l.append(side(j, v, 1)); r.append(side(j, v, -1)); done += 1; i = j
            if V[j] is None or done >= m: break
        out.append(l + r[::-1])
    return out
def loop(p, w): return trail([(x, y, w) for x, y in p], True)
def fill(p): return ("+", [p])
def hole(p): return ("-", [p])
def pen(p, w): return ("+", trail([(q[0], q[1], w) for q in p]))
def gap(p, w): return ("-", trail([(q[0], q[1], w) for q in p]))
def taper(p): return ("+", trail(spline(p, False)))          # a smooth line that changes its width: (x, y, w)
def frame(p, w): return ("+", loop(p, w))
def solid(p, g=5): return [("-", loop(p, 2 * g)), ("-", [p]), ("+", [p])]                     # black shape with a light seam of g units round it
def shell(p, w=9, g=5): return [("-", loop(p, w + 2 * g)), ("-", [p]), ("+", loop(p, w))]    # the same, only the contour
def penover(p, w, g=5): return [gap(p, w + 2 * g), pen(p, w)]
def _along(p):
    s = [0.0]
    for a, b in zip(p, p[1:]): s.append(s[-1] + math.dist(a, b))
    return s
def _at(p, s, x):
    for i in range(len(p) - 1):
        if s[i + 1] >= x or i == len(p) - 2:
            d = s[i + 1] - s[i] or 1e-6; t = (x - s[i]) / d; a, b = p[i], p[i + 1]; return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t), ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
def hose(pts, w, n, g=5, w1=None, r=5):
    """ribbed tube along a smooth line: n ribs, gaps of g units between them"""
    p = sm(pts); s = _along(p); L = s[-1]; w1 = w if w1 is None else w1; h = (L - g * (n - 1)) / n; out = []
    for i in range(n):
        a = i * (h + g); b = a + h; (pa, ta), (pb, tb) = _at(p, s, a), _at(p, s, b); wa, wb = (w + (w1 - w) * a / L) / 2, (w + (w1 - w) * b / L) / 2
        out.append(fill(R([(pa[0] - ta[1] * wa, pa[1] + ta[0] * wa), (pb[0] - tb[1] * wb, pb[1] + tb[0] * wb), (pb[0] + tb[1] * wb, pb[1] - tb[0] * wb), (pa[0] + ta[1] * wa, pa[1] - ta[0] * wa)], r)))
    return out

S = {}
# ================================================================ the robot
GLYPH = {"1": [[(1, 8), (9, 1), (9, 30)]], "0": [squircle(9, 15.5, 8, 14.5, 2.6) + [squircle(9, 15.5, 8, 14.5, 2.6)[0]]],
         "3": [P("M 1 5 C 5 -1 17 0 17 8 C 17 13 13 15 8 15 C 14 15 18 18 18 23 C 18 32 5 32 0 26")]}
def number(text, cx, cy, h, a, w):                          # light figures on a black ground
    k = h / 30; o = []; x = 0; adv = {"1": 18.5, "0": 26.5, "3": 27}
    for c in text: o += [gap([(u + x, v) for u, v in g], w / k) for g in GLYPH[c]]; x += adv[c]
    return move(move(o, -(x - 9) / 2, -15.5), cx, cy, k, a)
def boot(x, y, a=0, k=1):                                     # toe to the left, sole on y
    o = [fill(P("M -60 -10 C -63 -38 -44 -52 -20 -49 C -6 -47 2 -53 7 -66 C 18 -70 34 -70 46 -66 C 48 -46 53 -28 54 -10 C 54 -2 50 0 45 0 L -50 0 C -57 0 -60 -4 -60 -10 Z")), gap([(-62, -14), (55, -14)], 5)]
    o += [gap([(-13, -46), (-3, -32)], 5), gap([(-1, -51), (11, -38)], 5)]
    return move(o, x, y, k, a)
def claw(x, y, a, r=20, w=14, mouth=76): return move([pen(arc(0, 0, r, mouth / 2, 360 - mouth / 2, 26), w), fill(ell(-r - w / 2 - 3, 0, 10.5, 10.5))], x, y, 1, a)        # a hook on a ball joint; it opens to the right
def neck(x, y, a): return move([fill(R([(-15, v), (15, v), (15, v + 8.4), (-15, v + 8.4)], 4)) for v in (-10.6, 2.2)], x, y, 1, a)                                        # two ribs, the lower one stands in the notch of the trunk
def eye(x, y, k): return [fill(ell(x, y, 12.5 * k, 16.5 * k)), hole(ell(x - 3.4 * k, y - 5.4 * k, 4.5, 4.7))]
def loupe(x, y, r=33):                                        # a jeweller's glass in front of one eye: the pupil behind it looks bigger
    e = ell(x, y, r, r); return [gap(e + e[:1], 18), hole(e), frame(e, 9), fill(ell(x - 7, y - 1, 15.5, 17.5)), hole(ell(x - 11.6, y - 7, 5.3, 5.3)), pen(arc(x, y, r - 11.5, 20, 62, 8), 4.5)]
def head(face, cx, cy, a):                                    # a tin box with a glass front, looking to the left
    b = squircle(0, 0, 99, 66, 4.6); o = [("-", loop(b, 9)), fill(b), hole(squircle(-10, 0, 74, 46, 4.2))]
    o += [gap([(74, y), (87, y)], 5) for y in (-6, 8, 22)] + [gap([(66, -44), (82, -30)], 6.5), gap([(66, -30), (82, -44)], 6.5)]      # slits and a plaster
    if face == "l":
        o += loupe(-70, -7) + eye(8, -8, 1) + [pen(sm([(-6, -35), (9, -41), (26, -34)]), 7)]
        o += [pen(sm([(-28, 24), (-10, 33), (12, 31), (30, 17)]), 7), pen([(25, 12), (34, 19)], 7)]
    else:
        o += loupe(16, -8, 31) + eye(-58, -5, 1.05) + [pen(sm([(-70, -31), (-58, -34), (-46, -30)]), 6.5)]
        o += [fill(P("M -69 17 C -53 24.5 -31 24.5 -14.5 18 C -16.5 32 -28 41.5 -42 41 C -57 40.5 -67 31 -69 17 Z")), hole(ell(-39, 33.6, 10, 3.9, 2))]
    o += solid(R([(102, -23), (118, -19), (118, 21), (102, 25)], 7), 5); return move(o, cx, cy, 1, a)
def trunk(cx, cy, a):                                         # a chip in its package: notch, first-pin dot, pins; turned a little: its side on the right
    b = R([(-58, -72), (56, -72), (60, 72), (-60, 72)], 15); o = [("-", loop(b, 9)), fill(b), hole(R([(-29, -90), (13, -90), (13, -56), (-29, -56)], 9)), hole(ell(-43, 53, 6, 6)), gap([(40, -80), (43, 80)], 5)]
    for i in range(1, 4): o += [fill(R([(s * 50, -50 + i * 30), (s * 72, -50 + i * 30), (s * 72, -34 + i * 30), (s * 50, -34 + i * 30)], 4)) for s in (-1, 1)]
    return move(o, cx, cy, 1, a)
BK = .93                                                      # size of the boots
def bot_l():
    o = hose([(675, 746), (663, 759), (653, 775), (648, 793)], 27, 3) + hose([(736, 739), (754, 748), (769, 763), (776, 786)], 27, 3)
    o += boot(625, 864, 0, BK) + boot(771, 860, -15, BK)
    o += trunk(709, 662, -7) + number("1013", 697.5, 652, 27.5, -7, 6)
    o += [fill(ell(626, 616, 14, 14)), fill(ell(777, 606, 13, 13)), *neck(691.5, 588, -4)]
    o += head("l", 666, 504, 5) + [pen(sm([(702, 440), (710, 422), (736, 416)]), 8), fill(ell(740, 414, 13, 13))]
    o += hose([(794, 611), (811, 605), (823, 588), (827, 562), (821, 533), (813, 505)], 22, 6) + claw(809, 459, -95, 21, 15)
    return o
def bot_r():                                                  # the same robot turned round, stepping out
    f = 820; o = hose([(688, 752), (680, 765), (674, 779), (673, 794)], 27, 3) + hose([(746, 744), (764, 752), (778, 766), (784, 790)], 27, 3)
    o += boot(637, 858, 15, BK) + boot(763, 864, 0, BK)
    o += trunk(716, 668, -8)
    o += [fill(ell(632, 630, 14, 14)), fill(ell(784, 612, 13, 13)), *neck(698, 593.5, -4)]
    o += head("r", 682, 509.5, 7) + [pen(sm([(720, 449), (722, 430), (704, 418)]), 8), fill(ell(700, 416, 13, 13))]
    o += hose([(800, 622), (817, 638), (826, 664), (827, 697)], 22, 4) + claw(825, 743, 92, 21, 15)
    return move(o, flip=f) + number("1013", 2 * f - 704.5, 658, 27.5, 8, 6)
def tray(cx, cy, wrist, a=-36, rx=80, ry=15, d=74):           # a colander with a knob below, held by the claw; a = tilt, wrist = the side of the claw where the ball joint of the arm sits (degrees)
    o = [fill(P(f"M {-rx} 0 C {-rx} {d * .72} {-rx * .58} {d} 0 {d} C {rx * .58} {d} {rx} {d * .72} {rx} 0 Z")), gap(arc(0, 0, rx + 8, 180, 0, 24, ry + 12), 5), hole(ell(0, 0, rx, ry)), frame(ell(0, 0, rx, ry), 9)]
    o += [hole(ell(x, y, 5, 5)) for x, y in ((-47, 36), (-24, 41), (0, 43), (24, 41), (47, 36), (-24, 59), (0, 61), (24, 59))]
    o += [fill(R([(-6.5, d - 2), (6.5, d - 2), (6.5, d + 14), (10, d + 20), (8, d + 28), (-8, d + 28), (-10, d + 20), (-6.5, d + 14)], 3)), pen(arc(0, d + 26, 24, -40, 220, 30), 14.5), fill(ell(34 * math.cos(math.radians(wrist - a)), d + 26 + 34 * math.sin(math.radians(wrist - a)), 10.5, 10.5))]
    return move(o, cx, cy, 1, a)
S["bot_l"] = bot_l(); S["bot_r"] = bot_r()
S["arm_lu"] = tray(459, 490, 48) + hose([(605, 617), (588, 619), (571, 616), (554, 607)], 23, 3)
S["arm_ld"] = tray(446, 722, 8) + hose([(616, 637), (611, 690), (595, 755), (575, 794), (553, 810)], 23, 8)
S["arm_ru"] = move(tray(484, 494, 46) + hose([(611, 633), (596, 632), (580, 621)], 23, 2), flip=820)
S["arm_rd"] = move(tray(484, 730, -32) + hose([(622, 651), (621, 694), (611, 740), (584, 783)], 23, 6), flip=820)
# ================================================================ the crystals
GEM = [(-17, -23), (17, -23), (29, -7), (0, 25), (-29, -7)]
def gem(x, y, a, k=1):                                        # a cut stone in one piece: a black body, the three facets of the crown and one below are light (only a broken stone is cut through)
    panes = [[(-15.5, -18), (-11.5, -18), (-9.8, -9.4), (-21.5, -9.4)], [(-7, -18), (7, -18), (5, -9.4), (-5, -9.4)], [(15.5, -18), (11.5, -18), (9.8, -9.4), (21.5, -9.4)], [(-7, -4.6), (7, -4.6), (0, 17.4)]]
    return move([fill(R(GEM, 2.5))] + [hole(R(q, 1)) for q in panes], x, y, k, a)
# the places of the stones (middle of the box) and their turns: they tumble clockwise on the left, the other way round on the right
STONES = dict(lu=[(202, 344.5, 120), (249.5, 375, 175), (301, 408, 220), (348.5, 433.5, 300), (392, 479.5, 25)], ld=[(189, 558, 220), (239, 589.5, 290), (296, 618.5, 355), (350, 647.5, 40), (397.5, 688, 125)],
              ru=[(1422.5, 338, 325), (1368.5, 362, 270), (1313.5, 400.5, 205), (1260.5, 431.5, 160), (1214, 480, 90)], rd=[(1415, 556.5, 215), (1361.5, 592.5, 140), (1316.5, 621.5, 55), (1255.5, 650.5, 330), (1210.5, 693.5, 260)])
BELT = {}                                                     # name -> start, direction, normal (downwards), distance of the belt from the line of the stones, length
for b, c in STONES.items():
    (x0, y0, _), (x3, y3, _) = c[0], c[3]; L = math.dist((x0, y0), (x3, y3)); d = ((x3 - x0) / L, (y3 - y0) / L); n = (-d[1], d[0]) if d[0] > 0 else (d[1], -d[0]); stones = []; low = []
    for x, y, a in c:
        o = gem(0, 0, a, dict(lu=1, rd=.98).get(b, 1.04)); q = bounds(o); o = move(o, x - (q[0] + q[2]) / 2, y - (q[1] + q[3]) / 2); stones.append(o); low.append(max((px - x0) * n[0] + (py - y0) * n[1] for px, py in o[0][1][0]))
    h = sum(low[:4]) / 4; BELT[b] = ((x0, y0), d, n, h, L)
    for i, o in enumerate(stones): e = h - low[i] if i < 4 else 0; S[f"drop_{b}{i + 1}"] = move(o, e * n[0], e * n[1])                    # four lie on the belt with their lowest corner, the fifth one falls
CRACK = [(4.5, -23), (-4.5, -12), (5, -4), (-4, 6), (3.5, 13), (0, 25)]
def broken(x, y, k, lean=4, dx=2.6, line=3.6):                # a stone in two halves that lean apart: the crack goes right through, light lines part the crown from the point
    o = []
    for s in (-1, 1): o += move([fill(R([(s * 17, -23)] + CRACK + [(s * 29, -7)], 1.2)), gap([(s * 36, -7), (4.5 if s < 0 else 1.5, -7)], line), gap([(s * 17, -25), (s * 12, -7)], line)], s * dx, 0, 1, s * lean, (0, 25))
    return move(o, x, y, k)
def splinter(x, y, a, k=1):                                   # a corner of a stone with one light facet: it lies near the burst, the mouse carries it away
    p = R([(-17, -8), (-6, -18), (14, -13), (12, 0), (4, 5), (1, 18), (-8, 7)], 1.6); return move([("-", loop(p, 9 / k)), fill(p), hole(R([(-9, -7), (-3, -11.5), (6, -9), (-1, 6)], 1))], x, y, k, a)
def chip(x, y, a, n=0, k=1): return move([fill(R([[(-10, 5), (-2, -10), (10, 3)], [(-9, 6), (-7, -6), (3, -10), (10, 2)], [(-12, 2), (4, -7), (10, 4)], [(-6, 9), (-4, -10), (7, -5), (5, 7)]][n], 1.2))], x, y, k, a)
def burst(x, y, spikes, r0=33):                               # the blow: a black star, in it the broken stone, light
    p = []
    for i, (a, L) in enumerate(spikes):
        b = spikes[(i + 1) % len(spikes)][0]; b += 360 if b < a else 0; m, r = math.radians((a + b) / 2), math.radians(a); p += [(L * math.cos(r), L * math.sin(r)), (r0 * math.cos(m), r0 * math.sin(m))]
    turn = {"+": "-", "-": "+"}; return move([fill(R(p, .8))] + [(turn[k], g) for k, g in broken(0, -1, .86, 3, 3, 5)], x, y)
S["burst_l"] = burst(433, 897, [(-88, 62), (-48, 58), (-10, 61), (30, 60), (68, 56), (108, 58), (146, 61), (184, 58), (226, 61)])
S["burst_r"] = burst(1142, 895, [(-94, 64), (-54, 60), (-14, 62), (24, 59), (62, 62), (102, 57), (140, 61), (178, 60), (222, 63)], 34)
S["shards_l"] = splinter(350, 897, -20) + chip(355, 868, 20, 2) + splinter(516, 883, 62, .95) + chip(544, 901, -15, 1) + chip(515, 912, 160, 0, .8)
S["shards_r"] = chip(1031, 902, 12, 1) + splinter(1059, 883, -5, .95) + chip(1062, 912, 190, 2, .9) + chip(1222, 870, -30, 0) + splinter(1238, 897, 75)
def miss(x, y): return broken(x, y, 1.6, 2.6, 1.9, 2.75) + chip(x - 9, y - 50.5, 12, 0, .85) + chip(x + 14, y - 52.5, -20, 1, .75)            # the count of the misses: the same broken stone, two chips fly
S["miss_1"] = miss(1128.5, 344); S["miss_2"] = miss(1013.5, 344); S["miss_3"] = miss(900, 344)

# ================================================================ the mouse (feet at 0, 0; runs to the left)
SKULL = P("M -28 7 C -25 1 -18 -5 -12 -10 C -5 -17 8 -18 15 -11 C 22 -3 21 9 13 14 C 5 19 -11 19 -21 15 C -27 13 -30 11 -28 7 Z")
def mhead(x, y, a, back=False, other=False):                  # in profile, a pointed nose, two ears; back: it looks over its shoulder
    far, near = ell(-9.5, -17, 9.5, 11.5, -16), ell(13, -18.5, 13, 14, 20); o = [("-", loop(SKULL, 9.5)), fill(far), ("-", loop(near, 9)), fill(near), hole(ell(13.5, -19, 6.6, 7.6, 20)), fill(SKULL), fill(ell(-27.5, 7, 5, 4.7))]
    o += [hole(ell(-6.5, 2, 6.4, 6.8)), fill([(-16, 2.5), (3, -3.5), (3, -12), (-14, -12)])] if other else [hole(ell(-6, 0, 4.8, 6, 8))]                        # the mice of the right side: a sly eyelid
    return move(o, x, y, 1, a, flip=0 if back else None)
TRUNK = "M 4 -41 C 12 -43 18 -38 22 -31 C 28 -23 29 -12 21 -7 C 14 -4 4 -5 -1 -10 C -6 -16 -4 -24 -2 -30 C -1 -36 0 -40 4 -41 Z"
# pose -> trunk, tail and two legs with their widths, two feet (ellipses), arm, head (x, y, turn[, looks back]), splinter (x, y, turn[, size])
POSE = dict(leap=(TRUNK, [(20, -18, 8), (31, -18, 6.6), (37, -10, 6), (45, -13, 5.4), (48, -23, 4.8)], [[(3, -14, 13), (-8, -19, 10), (-16, -12, 8)], [(15, -12, 13), (22, -2, 10), (14, 5, 8)]], [(-21, -11, 8.5, 4.4, 12), (8, 7.5, 8.5, 4.4, 12)], [(8, -33), (-7, -33), (-23, -47)], (16, -58, 8), (-27, -71, 20)),
            step=("M 4 -41 C 12 -43 18 -38 21 -31 C 26 -22 27 -13 20 -8 C 13 -4 4 -5 -1 -10 C -6 -16 -4 -24 -2 -30 C -1 -36 0 -40 4 -41 Z", [(18, -17, 8), (28, -17, 6.6), (34, -25, 6), (31, -36, 5.4), (35, -46, 4.8)], [[(3, -14, 13), (1, -9, 10), (-2, -5, 8)], [(14, -13, 13), (21, -10, 10), (22, -7, 8)]], [(-7, -4.4, 9, 4.4, 0), (23.5, -6.5, 8, 4.4, -60)], [(7, -33), (0, -25), (-9, -24)], (9, -58, 8), (-22, -30, -4)),
            run=(TRUNK, [(20, -20, 8), (31, -21, 6.6), (38, -30, 6), (36, -41, 5.4), (41, -51, 4.8)], [[(3, -14, 13), (-7, -12, 10), (-13, -5.5, 8)], [(16, -12, 13), (25, -9.5, 10), (33, -10, 8)]], [(-19, -4.4, 9, 4.4, 0), (36.5, -7, 4.4, 8, 10)], [(7, -33), (0, -25), (-9, -24)], (9, -58, 12), (-23, -30, -2)),
            back=("M -2 -40 C 8 -44 16 -40 20 -32 C 26 -22 27 -13 20 -8 C 13 -4 4 -5 -1 -10 C -7 -16 -8 -24 -7 -30 C -6 -36 -5 -39 -2 -40 Z", [(19, -14, 8), (30, -14, 6.6), (39, -18, 6), (42, -28, 5.4), (48, -34, 4.8)], [[(1, -14, 13), (-10, -13, 10), (-17, -6, 8)], [(14, -11, 13), (23, -7, 10), (30, -4, 8)]], [(-23, -4.4, 9, 4.4, 0), (33, -4.6, 8, 4.4, -25)], [(4, -33), (-6, -27), (-15, -29)], (-1, -58, 4, True), (-29, -34, -10, .95)),
            peep=("M 0 -41 C 9 -44 16 -40 19 -32 C 24 -22 25 -13 19 -8 C 12 -4 4 -5 -1 -10 C -7 -16 -7 -24 -5 -30 C -4 -36 -3 -40 0 -41 Z", [(17, -16, 8), (27, -15, 6.6), (33, -20, 6), (31, -29, 5.4), (35, -36, 4.8)], [[(1, -14, 13), (-8, -12, 10), (-14, -6, 8)], [(13, -11, 13), (21, -7, 10), (26, -5, 8)]], [(-19, -4.4, 9, 4.4, 0), (28, -5, 8, 4.4, -35)], [(5, -33), (-3, -26), (-11, -27)], (4, -59, 2, True), (-22, -33, -6)))
def mouse(pose, x, y, k, right=False):
    body, tail, legs, feet, arm, face, loot = POSE[pose]; o = [taper(tail), fill(P(body))] + [taper(l) for l in legs] + [fill(ell(*q)) for q in feet] + splinter(*loot) + mhead(*face, other=right) + penover(sm(arm), 8.5, 4.5); return move(o, x, y, k, flip=0 if right else None)
S["mouse_l2"] = mouse("leap", 324.5, 801.5, .97); S["mouse_l3"] = mouse("step", 270, 881.5, .93); S["mouse_l4"] = mouse("run", 188.5, 881.5, .92); S["mouse_l5"] = mouse("back", 98.5, 881.5, .89)
S["mouse_r2"] = mouse("leap", 1279, 805.5, .97, True); S["mouse_r3"] = mouse("run", 1341, 881.5, .91, True); S["mouse_r4"] = mouse("step", 1418, 881.5, .93, True); S["mouse_r5"] = mouse("peep", 1496.5, 881.5, .94, True)

# ================================================================ the cat in the hatch
def mir(p): return [(-x, y) for x, y in p][::-1]
def cat(x, y, k):
    o = shell(P("M -62 60 C -100 72 -128 104 -134 170 L 92 170 C 97 130 92 84 62 60 Z"), 9, 0) + [fill(P("M -46 60 L 0 146 L 46 60 Z"))]            # a white coat, a black chest
    lap = R([(-60, 58), (-29, 66), (-1, 146), (-28, 118), (-46, 122), (-42, 106), (-67, 80)], 3); o += shell(lap, 6.5, 4) + shell(mir(lap), 6.5, 4)
    o += [pen([(56, 128), (80, 128)], 6), pen([(63, 112), (63, 122)], 6), pen([(73, 108), (73, 122)], 6)]                                          # a pocket with two pens
    o += shell(P("M -134 170 C -136 150 -122 136 -98 136 L -32 138 C -24 145 -24 163 -32 170 Z"), 8, 4) + solid(P("M -24 135 C -6 129 18 131 25 146 C 30 160 24 174 10 174 L -24 174 Z"), 4) + [gap([(5, 158), (8, 170)], 4.5), gap([(-8, 158), (-7, 170)], 4.5)]      # one arm on the sill
    h = solid(P("M -34 -62 C -18 -68 18 -68 34 -62 C 46 -84 60 -100 78 -111 C 90 -91 95 -66 93 -40 C 101 -24 104 -8 103 8 L 115 19 L 102 25 L 108 41 L 91 43 C 74 68 40 80 0 80 C -40 80 -74 68 -92 43 L -111 42 L -105 26 L -119 20 L -106 8 C -107 -8 -103 -24 -93 -40 C -95 -66 -90 -91 -78 -111 C -60 -100 -46 -84 -34 -62 Z"), 5)
    e = P("M -74 -86 C -64 -78 -56 -70 -51 -61 C -61 -56 -70 -50 -77 -43 C -80 -58 -79 -74 -74 -86 Z"); h += [hole(e), hole(mir(e))]
    h += [hole(P("M -74 -10 C -58 -14 -36 -8 -14 2 C -16 20 -30 30 -46 29 C -64 27 -74 12 -74 -10 Z")), hole(P("M 14 2 C 30 -12 52 -20 74 -18 C 78 6 68 26 50 29 C 32 31 18 20 14 2 Z"))]                        # half-closed eyes
    h += [fill(ell(-37, 9, 11, 16)), hole(ell(-39.5, 5, 3.8, 4.8)), fill(ell(52, 5, 11.5, 18)), hole(ell(49, -1, 4, 5.4)), gap(sm([(26, -34), (48, -45), (72, -38)]), 6.5)]                                              # he looks at the robot, one brow up
    h += [hole(P("M -9 29 C -4 27 4 27 9 29 C 8 36 3 40 0 40 C -3 40 -8 36 -9 29 Z")), gap([(0, 38), (0, 47)], 5), gap(sm([(0, 47), (-11, 54), (-24, 51)]), 5.5), gap(sm([(0, 47), (18, 58), (44, 54), (66, 36)]), 5.5), gap([(60, 31), (73, 40)], 5.5), hole(P("M 20 56 L 26 68 L 33 57 Z"))]
    return move(o + move(h, rot=4), x, y, k)
def bell(x, y, a, k=1):                                       # a hand bell, the end of its handle at x, y
    o = [pen([(0, 4), (0, 20)], 9), fill(P("M -8 18 C -18 22 -17 38 -25 49 L 25 49 C 17 38 18 22 8 18 Z")), fill(R([(-29, 53.5), (29, 53.5), (29, 61), (-29, 61)], 3.5)), fill(P("M -8 65 L 8 65 C 8 74 -8 74 -8 65 Z")), gap(sm([(-9, 27), (-10, 36), (-14, 43)]), 4.5)]
    return move(o + [pen(arc(0, 34, 42, -8, 22, 6), 5.5), pen(arc(0, 34, 42, 158, 188, 6), 5.5)], x, y, k, a)
S["cat"] = cat(388.5, 160, .968)
def paw(p, cuts): return solid(P(p), 4) + [gap(c, 4.2) for c in cuts]
# the arms come out from behind the right jamb of the hatch; the white sleeves end there
S["arm_up"] = [pen(sm([(523, 98), (538, 88), (556, 80)]), 8), pen(sm([(523, 132), (544, 123), (565, 112)]), 8), pen([(555, 78), (567, 112)], 10)] + paw("M 568 77 C 579 68 598 69 607 79 C 615 88 615 103 608 111 C 602 118 592 120 586 114 L 579 109 Z", [[(594, 99), (597, 113)], [(605, 95), (611, 106)]])
S["bell_up"] = bell(610, 120, -36, 1.06)
S["arm_down"] = [pen(sm([(523, 230), (542, 242), (555, 259), (563, 279)]), 8), pen(sm([(523, 267), (531, 278), (537, 295)]), 8), pen([(566, 277), (535, 296)], 10)] + paw("M 542 301 L 567 284 C 581 294 587 309 581 321 C 573 332 554 328 547 316 Z", [[(565, 311), (586, 305)], [(559, 318), (572, 331)]]) + bell(568, 325, -10, .95)

# ================================================================ the coloured print under the figures
PR = []
def put(ink, *ops, clear=None):                              # clear: shape that hides what was printed there before
    if clear is not None: [o.append(("-", [clear])) for _, o in PR]
    PR.append((ink, [x for o in ops for x in (o if isinstance(o, list) else [o])]))
def lines(*q, w=5): return [pen(p, w) for p in q]
def bar(x0, x1, y, w=8): return pen([(x0, y), (x1, y)], w)
def tube(p, w, wall=5): return [pen(p, w), gap(p, w - 2 * wall)]
def dial(x, y, r, a, w=5): return [frame(ell(x, y, r, r), w), pen([(x, y), (x + (r - 6) * math.cos(math.radians(a)), y + (r - 6) * math.sin(math.radians(a)))], 4.5)]
def gear(x, y, r, n, a=0): t = 2 * math.pi / n; return [fill([(x + q * math.cos(t * (i + e) + a), y + q * math.sin(t * (i + e) + a)) for i in range(n) for e, q in ((-.31, r), (-.2, r * 1.38), (.2, r * 1.38), (.31, r))]), hole(ell(x, y, r * .42, r * .42))]
def same(o): return o
def mx(o): return move(o, flip=801.5)                         # the right side is built like the left one
SH1, SH2 = 498, 751                                          # height of the two shelves on either side
for f in (same, mx): put("green", f([bar(40, 306, SH1), bar(40, 272, SH2), pen([(50, 781), (94, 754)], 5)]))
# ---- left, above: raw stones fall from a pipe with a tap into a hopper
put("green", lines([(91, 36), (91, 150)], [(117, 36), (117, 150)]), bar(84, 124, 153)); put("red", frame(ell(104, 92, 17, 17), 5), fill(ell(104, 92, 5, 5)), lines([(104, 78), (104, 106)], [(90, 92), (118, 92)], w=4.5), clear=ell(104, 92, 23, 23))
put("red", [x for x, y, a in ((76, 215, 14), (105, 213, 170), (134, 215, -16), (104, 180, 75)) for x in move([fill(R([(-9, -11), (9, -11), (15, -3), (0, 13), (-15, -3)], 1.5)), gap([(-19, -3), (19, -3)], 3.4)], x, y, 1, a)])
put("green", bar(54, 156, 236, 9), fill(R([(62, 236), (148, 236), (127, 294), (83, 294)], 4)), gap([(76, 253), (134, 253)], 5))
put("green", shell(R([(66, 304), (134, 304), (134, 452), (66, 452)], 9), 6, 0), [bar(84, 116, y, 5) for y in (402, 415, 428)], lines([(80, 455), (80, 494)], [(120, 455), (120, 494)], w=6)); put("red", dial(100, 350, 20, -48))
# ---- left, below: a furnace
put("green", tube(sm([(40, 527), (78, 527), (94, 531), (99, 545), (99, 556)]), 20), shell(P("M 66 747 L 66 598 C 66 546 132 546 132 598 L 132 747 Z"), 6, 0), bar(75, 123, 588, 5), frame(R([(91, 602), (107, 602), (107, 648), (91, 648)], 8), 5))
put("red", pen([(99, 622), (99, 639)], 6), fill(P("M 77 732 L 77 694 C 77 658 121 658 121 694 L 121 732 Z")), hole(P("M 99 724 C 85 724 82 708 91 696 C 93 703 96 703 97 696 C 97 688 101 680 106 675 C 106 688 115 698 114 710 C 113 719 107 724 99 724 Z")))
# ---- right, above: a big radio tube on a box
put("green", mx([frame(P("M 88 300 C 88 286 72 270 72 232 L 72 132 C 72 108 92 96 106 92 L 111 74 L 116 92 C 130 96 150 108 150 132 L 150 232 C 150 270 134 286 134 300 Z"), 6), fill(R([(78, 308), (144, 308), (138, 328), (84, 328)], 4))] + lines([(91, 276), (91, 142)], [(131, 276), (131, 142)], [(84, 142), (138, 142)])))
put("red", mx([pen(sm([(104, 278), (103, 200), (106, 170), (111, 162), (116, 170), (119, 200), (118, 278)]), 5)] + [bar(97, 125, y, 4.5) for y in (196, 214, 232, 250)]))
put("green", mx(shell(R([(66, 336), (134, 336), (134, 452), (66, 452)], 9), 6, 0) + lines([(80, 455), (80, 494)], [(120, 455), (120, 494)], w=6))); put("red", mx([fill(ell(82, y, 8, 8)) for y in (364, 388)] + [bar(84, 116, y, 5) for y in (416, 430)]))
# ---- right, below: a mill with toothed wheels
put("green", mx(shell(R([(66, 542), (134, 542), (134, 747), (66, 747)], 9), 6, 0) + [bar(75, 123, 588, 5)])); put("red", mx([fill(P("M 82 534 C 82 513 118 513 118 534 Z"))] + gear(94, 630, 16, 10) + gear(110, 668, 11.5, 7, .3) + [bar(84, 116, y, 5) for y in (706, 719)]))
# ---- the four belts, in front of the machines
def on(b, t, u): (x, y), d, n = BELT[b][:3]; return (x + d[0] * t + n[0] * u, y + d[1] * t + n[1] * u)        # a point of the belt: t along it, u below the line of the stones
def belt(b, t0, t1, legs, floor, r=13):
    h, L = BELT[b][3:]; u = h + 9 + r; a, e = on(b, t0, u), on(b, L + t1, u); g = math.degrees(math.atan2(e[1] - a[1], e[0] - a[0])); n = round((L + t1 - t0) / 42)
    ring = lambda r: arc(e[0], e[1], r, g - 90, g + 90, 14) + arc(a[0], a[1], r, g + 90, g + 270, 14)
    put("red", frame(ring(r), 4.6), [fill(ell(*on(b, t0 + (L + t1 - t0) * i / n, u), 4.4, 4.4)) for i in range(n + 1)], clear=ring(r + 7))
    for t in legs: x, y = on(b, t, u + 15); put("green", pen([(x, y), (x, floor - 4)], 6), bar(x - 9, x + 9, floor - 6, 5))
belt("lu", -38, 6, (20, 122), SH1); belt("ld", -38, 4, (14, 82), SH2); belt("ru", -36, 8, (30, 140), SH1); belt("rd", -38, 6, (12, 84), SH2)
# ---- the hatch: jambs, sill, an open shutter
put("green", pen([(236.5, 36), (236.5, 339), (509.5, 339), (509.5, 36)], 6))
put("red", shell(P("M 224 58 L 170 82 L 170 274 L 224 298 Z"), 5, 0), [pen([(214, 94 + i * 38), (180, 107 + i * 33)], 4.6) for i in range(5)])
# ---- a shelf with a cactus and glassware
put("green", bar(640, 836, 388, 7), fill(P("M 662 352 C 658 318 660 300 672 300 C 684 300 686 318 682 352 Z")), pen(sm([(684, 336), (696, 334), (697, 318)]), 8), pen(sm([(660, 342), (650, 338), (649, 326)]), 8), gap([(672, 310), (672, 346)], 3.6), bar(780, 830, 344, 5))
put("red", fill(R([(652, 356), (692, 356), (686, 384), (658, 384)], 3)), fill(P("M 722 354 C 730 349 738 358 746 354 C 752 351 756 352 759 354 L 764 373 C 765 377 764 378 761 378 L 719 378 C 716 378 715 377 716 373 Z")), fill(ell(738, 340, 4, 4)), fill(ell(745, 326, 3.2, 3.2)))
put("green", frame(P("M 728 296 L 728 322 L 710 372 C 707 382 711 384 716 384 L 764 384 C 769 384 773 382 770 372 L 752 322 L 752 296 Z"), 5), pen([(722, 295), (758, 295)], 6), [frame(P(f"M {x - 7} 322 L {x - 7} 372 C {x - 7} 382 {x + 7} 382 {x + 7} 372 L {x + 7} 322 Z"), 4.5) for x in (791, 815)])
put("red", fill(P("M 788 350 L 794 350 L 794 371 C 794 376 788 376 788 371 Z")), fill(P("M 812 340 L 818 340 L 818 371 C 818 376 812 376 812 371 Z")))
# ---- a hanging plant
def vine(p, n, w=4.5):
    q = sm(p); s = _along(q); o = [pen(q, w)]
    for i in range(1, n + 1):
        (x, y), (dx, dy) = _at(q, s, s[-1] * i / n); g = math.degrees(math.atan2(dy, dx))
        for k in (-1, 1): r = math.radians(g + k * 58); o.append(fill(ell(x + 9 * math.cos(r), y + 9 * math.sin(r), 9.5, 4.8, g + k * 58)))
    return o
def leaf(x, y, a, L, w=7.5): return move([fill(P(f"M 0 0 C {L * .3} {-w} {L * .7} {-w * .9} {L} 0 C {L * .7} {w * .9} {L * .3} {w} 0 0 Z"))], x, y, 1, a)
put("green", [q for x, a, L in ((-13, -152, 34), (-8, -118, 42), (0, -90, 38), (8, -62, 42), (13, -28, 34)) for q in leaf(1372 + x, 116, a, L)], vine([(1346, 116), (1328, 122), (1321, 152), (1327, 200)], 5), vine([(1398, 116), (1417, 122), (1424, 154), (1416, 218)], 6))
put("green", lines([(1372, 36), (1342, 118)], [(1372, 36), (1402, 118)], w=4)); put("red", fill(P("M 1337 121 L 1407 121 C 1406 146 1393 159 1372 159 C 1351 159 1338 146 1337 121 Z")))
# ---- floor: the way of the mice; the slab under the robot is a chip as well, wired to the two words
for f in (same, mx): put("green", f([bar(40, 322, 892, 6)]))
put("green", bar(552, 1034, 882, 5))
LETTER = {"К": [[(1, 1), (1, 20)], [(13, 1), (2, 11), (13, 20)]], "Б": [[(12, 1), (1, 1), (1, 20), (8, 20), (13, 18), (14, 14.5), (13, 11), (8, 9.5), (1, 9.5)]], "В": [[(1, 1), (8, 1), (12, 3), (12, 8), (8, 10), (1, 10), (9, 10), (13, 12.5), (13, 17.5), (9, 20), (1, 20), (1, 1)]],
          "1": [[(2, 6), (7, 1), (7, 20)]], "0": [ell(7.5, 10.5, 6, 9.5) + ell(7.5, 10.5, 6, 9.5)[:1]], "3": [[(2, 3), (6, 1), (11, 2.5), (12, 6), (10, 9), (6, 10), (11, 11.5), (13, 15), (11, 19), (6, 20), (1, 18)]], "2": [[(1, 5), (4, 1.5), (9, 1.5), (12, 5), (11, 9), (1, 20), (13, 20)]], "-": [[(2, 11), (10, 11)]]}
put("green", fill(R([(508, 925), (1064, 925), (1064, 957), (508, 957)], 5)), [fill(R([(x - 9, 962), (x + 9, 962), (x + 9, 970), (x + 5, 982), (x - 5, 982), (x - 9, 970)], 2)) for x in range(534, 1050, 36)], hole(ell(530, 941, 5.5, 5.5)))
def text(t, x, y, k, w, wide={"1": 8, "-": 11}, space=5.5):      # light letters, x = the middle
    L = sum(wide.get(c, 14) + space for c in t) - space; o = []; q = x / k - L / 2
    for c in t: o += [gap([((q + u) * k, y + v * k) for u, v in g], w) for g in LETTER[c]]; q += wide.get(c, 14) + space
    return o
put("green", text("КБ1013ВК1-2", 786, 930.5, 1.02, 4.4))
put("green", pen(sm([(300, 940), (324, 948), (346, 968), (400, 973), (460, 970), (500, 948)]), 5), pen(sm([(1306, 942), (1282, 950), (1258, 968), (1200, 973), (1120, 970), (1072, 948)]), 5))
PRINT = [(c, [x for k, o in PR if k == c for x in o]) for c in ("green", "red", "black") if any(k == c for k, _ in PR)]              # no black in the print: what is black on this glass is alive

def check():
    """figures beyond their box by more than 12 units, figures closer than 5 units to each other, figures closer than 6 units to the print"""
    import cv2; k = 2; box = json.load(open(os.path.join(HERE, "layout.json"))); on = lambda o: np.asarray(mask(o, k, ss=1)) > 127; far = lambda m: cv2.distanceTransform((~m).astype(np.uint8), cv2.DIST_L2, 5) / k; M = {n: on(o) for n, o in S.items()}; bad = []
    for n, m in M.items():
        y, x = np.nonzero(m); q = box[n]; e = max(q[0] - x.min() / k, q[1] - y.min() / k, x.max() / k - q[2], y.max() / k - q[3])
        if e > 12: bad.append(f"{n} leaves its box by {e:.1f}")
    names = list(M); near = []
    for i, a in enumerate(names):
        d = far(M[a]); near += [(round(float(d[M[b]].min()), 1), a, b) for b in names[i + 1:]]
    d = far(np.any([on(o) for _, o in PRINT], 0)); air = sorted((round(float(d[m].min()), 1), n) for n, m in M.items())
    bad += [f"{a} and {b}: {v} apart" for v, a, b in near if v < 5] + [f"{n}: {v} from the print" for v, n in air if v < 6]
    print("figures", len(S), "| nearest neighbours", sorted(near)[:3], "| nearest to the print", air[:3], "| faults:", bad or "none")
if __name__ == "__main__": save(S, os.path.join(HERE, "figures.json")); check()
