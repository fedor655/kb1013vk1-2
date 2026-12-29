"""inkkit.py : a small pen for drawing the figures of an LCD game.

Canvas 1616 x 1038 units, x to the right, y down.  A figure ("segment") is a list of operations made by the functions below; every operation adds ink
(or removes it with cut(...)), later operations act on what is there already.  Ink is black or nothing: no grey, no colours.

    S = {}                                             # name -> list of operations
    S["cat"] = [ blob([(x, y), ...]),                 # smooth closed shape through the points, filled
                  poly([(x, y), ...]),                 # the same with sharp corners
                  ink([(x, y, w), ...]),               # a pen stroke along a smooth line, w = width at that point (taper it: 3 -> 9 -> 4)
                  line([(x, y, w), ...]),              # a stroke with sharp bends
                  oval(cx, cy, rx, ry, rot=0),         # filled ellipse, rot in degrees
                  ring(cx, cy, rx, ry, w, rot=0),      # outline of an ellipse, w = width of the line
                  *outline([(x, y), ...], w),          # closed smooth outline (inside empty); clears its inside first, so it hides what was drawn before
                  cut(blob([...])), cut(ink([...])) ]  # removes ink: highlights, eyes, folds inside black areas
    move(ops, dx, dy, scale=1, rot=0, about=(cx, cy), flip=None)      # flip = x of a vertical mirror line; returns new operations

    show(S, "out.png", scale=1, box=(x0, y0, x1, y1), lit=None, back=None)      # picture on the LCD colour; lit = names to draw black (default all), the rest pale
"""
import math, json, numpy as np
from PIL import Image, ImageDraw
W, H = 1616, 1038
def spline(p, closed, n=14):
    p = [tuple(map(float, q)) for q in p]; m = len(p)
    if m < 3: return p
    get = (lambda i: p[i % m]) if closed else (lambda i: p[max(0, min(m - 1, i))]); out = []
    for i in range(m if closed else m - 1):
        a, b, c, d = get(i - 1), get(i), get(i + 1), get(i + 2); k = max(4, min(40, int(math.hypot(c[0] - b[0], c[1] - b[1]) / 3)))
        # centripetal Catmull-Rom: no loops at uneven spacing
        t = [0.0]
        for u, v in ((a, b), (b, c), (c, d)): t.append(t[-1] + max(1e-3, math.hypot(v[0] - u[0], v[1] - u[1])) ** .5)
        for j in range(k):
            x = t[1] + (t[2] - t[1]) * j / k; q = []
            for z in range(len(b)):
                L = lambda u, v, s, e: ((e - x) * u + (x - s) * v) / (e - s)
                A1, A2, A3 = L(a[z], b[z], t[0], t[1]), L(b[z], c[z], t[1], t[2]), L(c[z], d[z], t[2], t[3]); B1, B2 = L(A1, A2, t[0], t[2]), L(A2, A3, t[1], t[3]); q.append(L(B1, B2, t[1], t[2]))
            out.append(tuple(q))
    if not closed: out.append(p[-1])
    return out
def _stroke(p):                                              # variable width: a quadrilateral per step and a circle at every point
    o = []
    for (x0, y0, w0), (x1, y1, w1) in zip(p, p[1:]):
        d = math.hypot(x1 - x0, y1 - y0)
        if d < 1e-6: continue
        nx, ny = (y0 - y1) / d / 2, (x1 - x0) / d / 2; o.append([(x0 + nx * w0, y0 + ny * w0), (x1 + nx * w1, y1 + ny * w1), (x1 - nx * w1, y1 - ny * w1), (x0 - nx * w0, y0 - ny * w0)])
    for x, y, w in p: o.append([(x + w / 2 * math.cos(a), y + w / 2 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 13)[:-1]])
    return o
def blob(p): return ("+", [spline(p, True)])
def poly(p): return ("+", [[tuple(map(float, q)) for q in p]])
def ink(p): return ("+", _stroke(spline(p, False)))
def line(p): return ("+", _stroke([tuple(map(float, q)) for q in p]))
def _ell(cx, cy, rx, ry, rot): r = math.radians(rot); return [(cx + rx * math.cos(a) * math.cos(r) - ry * math.sin(a) * math.sin(r), cy + rx * math.cos(a) * math.sin(r) + ry * math.sin(a) * math.cos(r)) for a in np.linspace(0, 2 * math.pi, 49)[:-1]]
def oval(cx, cy, rx, ry, rot=0): return ("+", [_ell(cx, cy, rx, ry, rot)])
def ring(cx, cy, rx, ry, w, rot=0): q = _ell(cx, cy, rx, ry, rot); return ("+", _stroke([(x, y, w) for x, y in q + q[:1]]))
def outline(p, w): q = spline(p, True); return [("-", [q]), ("+", _stroke([(x, y, w) for x, y in q + q[:1]]))]
def cut(op): return ("-", op[1])
def move(ops, dx=0, dy=0, scale=1, rot=0, about=(0, 0), flip=None):
    r = math.radians(rot); c, s = math.cos(r), math.sin(r)
    def f(q):
        x, y = q[0], q[1]
        if flip is not None: x = 2 * flip - x
        x, y = (x - about[0]) * scale, (y - about[1]) * scale; return (x * c - y * s + about[0] + dx, x * s + y * c + about[1] + dy)
    return [(k, [[f(q) for q in g] for g in gs]) for k, gs in ops]
def mask(ops, scale=2, box=(0, 0, W, H), ss=3):
    k = scale * ss; w, h = int(round((box[2] - box[0]) * k)), int(round((box[3] - box[1]) * k)); im = Image.new("L", (w, h), 0); d = ImageDraw.Draw(im)
    for op, gs in ops:
        for g in gs:
            if len(g) > 2: d.polygon([((x - box[0]) * k, (y - box[1]) * k) for x, y in g], fill=255 if op == "+" else 0)
    return im.resize((max(1, w // ss), max(1, h // ss)), Image.BOX)
def bounds(ops): q = [p for op, gs in ops if op == "+" for g in gs for p in g]; return tuple(round(v) for v in (min(p[0] for p in q), min(p[1] for p in q), max(p[0] for p in q), max(p[1] for p in q)))
def show(S, fn, scale=1, box=(0, 0, W, H), lit=None, back=None, colour=(187, 197, 176), dark=(24, 28, 24), pale=.05):
    w, h = int(round((box[2] - box[0]) * scale)), int(round((box[3] - box[1]) * scale)); im = Image.new("RGB", (w, h), colour) if back is None else back.resize((w, h)).convert("RGB")
    for n, ops in S.items():
        a = mask(ops, scale, box).resize((w, h)); on = lit is None or n in lit; a = a.point(lambda v: int(v * (.92 if on else pale))); im.paste(Image.new("RGB", (w, h), dark), (0, 0), a)
    im.save(fn); return im
def overlaps(S, gap=4):                                      # pairs of figures that touch or stand closer than gap units
    m = {n: np.asarray(mask(o, .5, ss=2)) > 60 for n, o in S.items()}; out = []; import cv2; k = np.ones((max(1, gap // 2) * 2 + 1,) * 2, np.uint8); names = list(m); D = {n: cv2.dilate(m[n].astype(np.uint8), k) > 0 for n in names}
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            c = int((D[a] & m[b]).sum())
            if c: out.append((a, b, c))
    return out
def save(S, fn): json.dump({n: [[k, [[[round(x, 1), round(y, 1)] for x, y in g] for g in gs]] for k, gs in ops] for n, ops in S.items()}, open(fn, "w"))
def load(fn): return {n: [(k, [[tuple(q) for q in g] for g in gs]) for k, gs in ops] for n, ops in json.load(open(fn)).items()}
