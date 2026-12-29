# egg chains from long recordings: track single segment moves (one off + one on in the same window change)
import sys, glob, collections, numpy as np
R = [np.load(f) for f in sorted(glob.glob(sys.argv[1]))]
def nm(i): return f"{'H1' if (i // 4) % 2 == 0 else 'H2'}.o{i // 8}.{i % 4}"
WOLF = {8 + 1, 8 + 0, 8 + 3, 12 + 1, 12 + 2, 12 + 3}   # o1 segments (H1 idx 8..11, H2 idx 12..15)
DIG = set(range(40, 64))                                 # o5..o7 digits (H1/H2)
for r in R:
    s = r[:, :72]; ch = (np.abs(np.diff(s.astype(int), axis=0)).sum(1) > 0); print("run last change", np.where(ch)[0].max() * 0.05, "score", r[-1, 73])
pairs = collections.Counter(); onsets = collections.Counter(); offs = collections.Counter(); cnt = collections.Counter()
for r in R:
    s = r[100:, :72].astype(int); prev = s[0]
    for x in s[1:]:
        if (x != prev).any():
            on = [b for b in np.where((x == 1) & (prev == 0))[0] if b not in WOLF and b not in DIG]
            off = [a for a in np.where((x == 0) & (prev == 1))[0] if a not in WOLF and a not in DIG]
            for a in off:
                offs[a] += 1
                for b in on: pairs[(a, b)] += 1
            for b in on: onsets[b] += 1
            prev = x
    for i in range(72): cnt[i] += int(s[:, i].sum())
print("segment on-time (windows) and onsets, offsets:")
for i in range(72):
    if i in WOLF or i in DIG: continue
    print(f"  {nm(i)}: on {cnt[i]:5d}  onsets {onsets[i]:4d}  offs {offs[i]:4d}")
print("successions a->b (count / offs[a]):")
for a in range(72):
    if a in WOLF or a in DIG or offs[a] == 0: continue
    best = sorted(((pairs[(a, b)], b) for b in range(72) if pairs[(a, b)]), reverse=True)[:3]
    print(f"  {nm(a):9s} -> " + ", ".join(f"{nm(b)} {n}/{offs[a]}" for n, b in best))
