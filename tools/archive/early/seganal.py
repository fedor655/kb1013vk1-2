# infer segment roles from recorded windows: joystick correlation, egg-step chains, catch/miss events
import sys, glob, collections, numpy as np
R = [np.load(f) for f in sorted(glob.glob(sys.argv[1]))]
def nm(i): return f"{'H1' if (i // 4) % 2 == 0 else 'H2'}.o{i // 8}.{i % 4}"
POS = ["rd", "ru", "ld", "lu"]
allw = np.concatenate([r[60:] for r in R])
seg, pos = allw[:, :72], allw[:, 72]
print("== joystick-correlated segments: P(on | pos)")
for i in range(72):
    p = [seg[pos == k, i].mean() for k in range(4)]
    if max(p) > 0.9 and sorted(p)[-2] < 0.1: print(f"  {nm(i)}: on for {POS[int(np.argmax(p))]}  {np.round(p, 2)}")
print("== always on (>.98):", [nm(i) for i in range(72) if seg[:, i].mean() > 0.98])
print("== never on:", [nm(i) for i in range(72) if seg[:, i].max() == 0])
# transitions between successive *distinct* states: single off->on pairs
pairs = collections.Counter(); onsets = collections.Counter(); offs = collections.Counter()
for r in R:
    s = r[60:, :72].astype(int); prev = s[0]
    for x in s[1:]:
        if (x != prev).any():
            on = np.where((x == 1) & (prev == 0))[0]; off = np.where((x == 0) & (prev == 1))[0]
            for a in off:
                for b in on: pairs[(a, b)] += 1
            for b in on: onsets[b] += 1
            for a in off: offs[a] += 1
            prev = x
print("== strongest off->on successions (egg steps?)")
succ = {}
for (a, b), n in pairs.most_common(400):
    if n >= 0.6 * min(offs[a], onsets[b]) and n >= 4:
        succ.setdefault(a, []).append((b, n))
for a in sorted(succ): print(f"  {nm(a)} -> " + ", ".join(f"{nm(b)}({n})" for b, n in succ[a]))
