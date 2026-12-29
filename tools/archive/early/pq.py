"""pq.py <work> x,y ... : net ids on the metal (gnetM) and diffusion (gnetD) maps at points (and a 5x5 vote)"""
import sys, os, collections
import numpy as np
w = sys.argv[1]
gM = np.load(os.path.join(w, "gnetM.npy"), mmap_mode="r"); gD = np.load(os.path.join(w, "gnetD.npy"), mmap_mode="r")
for a in sys.argv[2:]:
    x, y = [int(round(float(v))) for v in a.split(",")[:2]]
    def vote(g):
        b = np.asarray(g[y-2:y+3, x-2:x+3]).ravel(); return collections.Counter(int(v) for v in b).most_common(3)
    print(f"({x},{y}) M={int(gM[y,x])} {vote(gM)}  D={int(gD[y,x])} {vote(gD)}")
