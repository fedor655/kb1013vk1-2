"""typemap.py <work> <netlist.json> out.jpg : n (blue) / p (red) / chan (green ring) transistors over the die overview"""
import sys, os, json, numpy as np, cv2
work, nlp, out = sys.argv[1:4]
tl = json.load(open(os.path.join(work, "tiles", "tiles.json")))
die = tl["die"]
im = cv2.imread(os.path.join(work, "chip_overview.jpg"))
H, W = im.shape[:2]
# die = [x0, y0, x1, y1] in nm frame? fall back to tile extent
xs0 = min(t["core"][0] for t in tl["tiles"]); ys0 = min(t["core"][1] for t in tl["tiles"])
xs1 = max(t["core"][2] for t in tl["tiles"]); ys1 = max(t["core"][3] for t in tl["tiles"])
print("die", die, "tiles extent", xs0, ys0, xs1, ys1, "overview", W, H)
nl = json.load(open(nlp))
sx = W / float(sys.argv[4]) if len(sys.argv) > 4 else None
