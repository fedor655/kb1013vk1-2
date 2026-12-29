"""build_art.py : the drawings of the glass -> art.js   (python -X utf8 build_art.py [pictures])
figures.py (robot, trays, crystals, cat, mice, misses and the coloured print) and signs.py (digits, the clock face, the words), both made with inkkit.py, are rasterised, their corners
rounded a little like an etched electrode, and turned into outlines.  Units of the paths: a quarter of a unit of the 1616 x 1038 canvas.  With the word "pictures" the finished art.js is
read back and shown: all_on.png (everything lit) and play.png (a moment of the game)."""
import sys, os, json, re
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from inkkit import *
K = 4                                                       # pixels per unit
def trace(a, k, x0, y0, eps):                               # mask -> outline, holes included (fill-rule evenodd)
    c, _ = cv2.findContours((a > 127).astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE); out = []
    for q in c:
        if len(q) < 8 or abs(cv2.contourArea(q)) < 7 * k * k: continue
        p = q[:, 0, :].astype(float); w = 2 * k + 1                                                                    # the staircase of the pixels is smoothed away
        if len(p) > 3 * w: e = np.concatenate([p[-(w // 2):], p, p[:w // 2]]); g = np.hanning(w + 2)[1:-1]; g /= g.sum(); s = np.stack([np.convolve(e[:, j], g, "valid") for j in (0, 1)], 1); d = np.hypot(*(s - p).T); p = np.where((d > .9 * k)[:, None], p, s)
        p = cv2.approxPolyDP(((p + .5) / k + (x0, y0)).astype(np.float32).reshape(-1, 1, 2), eps, True)[:, 0, :]; r = np.round(p * 4).astype(int); m = "M%d %d" % tuple(r[0]); prev = r[0]; s = ""
        for z in r[1:]:
            dx, dy = z - prev; prev = z
            if dx or dy: s += f"{dx}" + (f"{dy}" if dy < 0 else f" {dy}") + " "
        out.append(m + "l" + s.strip().replace(" -", "-") + "z")
    return "".join(out)
def figure(ops, r, eps=.12):                                 # r = rounding of the corners in units
    x0, y0, x1, y1 = bounds(ops); box = (x0 - 8, y0 - 8, x1 + 8, y1 + 8); a = np.asarray(mask(ops, K, box, ss=2)); return trace(cv2.GaussianBlur(a, (0, 0), r * K), K, box[0], box[1], eps)
PLACE = {"H1.o1.1": "bot_l", "H2.o1.2": "bot_r", "H2.o1.1": "arm_lu", "H1.o1.0": "arm_ld", "H2.o1.3": "arm_ru", "H1.o1.3": "arm_rd", "H2.o4.3": "cat", "H2.o4.2": "arm_up", "H1.o4.2": "bell_up", "H1.o4.3": "arm_down", "H2.o6.0": "miss_1", "H2.o4.1": "miss_2", "H2.o4.0": "miss_3",
         "H2.o2.3": "burst_l", "H1.o2.3": "shards_l", "H2.o1.0": "mouse_l2", "H2.o2.2": "mouse_l3", "H2.o2.1": "mouse_l4", "H1.o2.1": "mouse_l5", "H1.o0.0": "burst_r", "H2.o0.0": "shards_r", "H1.o0.3": "mouse_r2", "H1.o0.1": "mouse_r3", "H1.o0.2": "mouse_r4", "H2.o0.2": "mouse_r5",
         "H2.o3.0": "drop_lu1", "H1.o3.0": "drop_lu2", "H1.o3.1": "drop_lu3", "H2.o3.1": "drop_lu4", "H2.o3.2": "drop_lu5", "H1.o3.2": "drop_ld1", "H1.o3.3": "drop_ld2", "H2.o3.3": "drop_ld3", "H2.o2.0": "drop_ld4", "H1.o2.0": "drop_ld5",
         "H2.o7.0": "drop_ru1", "H2.o8.3": "drop_ru2", "H1.o8.3": "drop_ru3", "H1.o8.2": "drop_ru4", "H2.o8.2": "drop_ru5", "H1.o8.1": "drop_rd1", "H2.o8.1": "drop_rd2", "H1.o8.0": "drop_rd3", "H2.o8.0": "drop_rd4", "H2.o0.3": "drop_rd5"}
def main():
    import figures; g = dict(globals()); exec(open(os.path.join(HERE, "signs.py"), encoding="utf-8").read(), g)
    F = figures.S; miss = [v for v in PLACE.values() if v not in F]; S = {k: figure(F[v], .8) for k, v in PLACE.items() if v in F}; S.update({k: figure(o, 1.3) for k, o in g["SIGNS"].items()})
    pr = [[c, figure(o, 1.1, .15)] for c, o in figures.PRINT]; js = "window.ART=" + json.dumps(dict(seg=S, print=pr), ensure_ascii=False, separators=(",", ":")) + ";\n"
    open(os.path.join(HERE, "art.js"), "w", encoding="utf-8", newline="\n").write(js); print("figures", len(S), "missing", miss, "print layers", len(pr), "file", len(js)); print("touching", overlaps({k: F[k] for k in F}, 4))

# ---------------------------------------------------------------- pictures of the finished file
INK = dict(black=(24, 28, 44), red=(178, 40, 28), green=(12, 100, 72)); GLASS = (146, 156, 146)
def path(d): return [np.cumsum([[int(v) for v in re.findall(r"-?\d+", m)]] + [list(q) for q in np.array([int(v) for v in re.findall(r"-?\d+", l)]).reshape(-1, 2)], 0) / 4 for m, l in re.findall(r"M([^l]*)l([^z]*)z", d)]
def paint(im, d, colour, scale, box, light=1.0, ss=3):      # evenodd: the parts are laid over each other with "exclusive or"
    q = path(d)
    if not q: return
    k = scale * ss; a = np.concatenate(q); x0, y0 = [max(0, int((v - b) * scale) - 2) for v, b in zip(a.min(0), box)]; x1, y1 = [min(m, int((v - b) * scale) + 3) for v, b, m in zip(a.max(0), box, im.size)]
    if x1 <= x0 or y1 <= y0: return
    m = np.zeros(((y1 - y0) * ss, (x1 - x0) * ss), np.uint8)
    for p in q: t = np.zeros_like(m); cv2.fillPoly(t, [np.round(((p - box[:2]) * scale - (x0, y0)) * ss * 16).astype(np.int32)], 255, shift=4); m ^= t
    a = Image.fromarray(m).resize((x1 - x0, y1 - y0), Image.BOX).point(lambda v: int(v * light)); im.paste(Image.new("RGB", a.size, colour), (x0, y0), a)
def picture(fn, lit=None, scale=1, box=(0, 0, W, H), ghost=.03):
    art = json.loads(open(os.path.join(HERE, "art.js"), encoding="utf-8").read()[len("window.ART="):].rstrip().rstrip(";")); im = Image.new("RGB", (int((box[2] - box[0]) * scale), int((box[3] - box[1]) * scale)), GLASS)
    for ink, d in art["print"]: paint(im, d, INK[ink], scale, box)
    for n, d in art["seg"].items(): paint(im, d, INK["black"], scale, box, .96 if lit is None or n in lit else ghost)
    im.save(os.path.join(HERE, fn)); return im
STROKE = dict(a="H1.o{}.1", b="H1.o{}.0", c="H1.o{}.3", d="H2.o{}.3", e="H2.o{}.2", f="H2.o{}.1", g="H1.o{}.2"); DIGIT = dict(zip("0123456789", "abcdef bc abdeg abcdg bcfg acdfg acdefg abc abcdefg abcdfg".split()))
def digit(place, c): return {STROKE[s].format(place) for s in DIGIT[c]}      # place 5, 6, 7 from left to right
def scene(names, number="", signs=()): back = {v: k for k, v in PLACE.items()}; return {back[n] for n in names} | set(signs) | set().union(*[digit(8 - len(number) + i, c) for i, c in enumerate(number)])
PLAY = scene("bot_l arm_lu drop_lu2 drop_lu5 drop_ld1 drop_ld3 drop_ru3 drop_rd2 miss_1".split(), "47", ["H1.o2.2"])
if __name__ == "__main__":
    main()
    if "pictures" in sys.argv: picture("all_on.png"); picture("play.png", PLAY)
