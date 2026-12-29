import subprocess, sys
"""runexam.py from to parts [deep] : the exam with programs that are in no game, several processes at the lowest priority"""
a, b, n = map(int, sys.argv[1:4]); extra = sys.argv[4:]; step = (b - a + n) // n
P = [subprocess.Popen(["node", "exam2.js", str(a + k * step), str(min(b, a + (k + 1) * step - 1)), "12", "q"] + extra, stdout=open(f"big_{'deep_' if extra else ''}{a + k * step}.txt", "w", encoding="utf8"), creationflags=0x40) for k in range(n) if a + k * step <= b]
[p.wait() for p in P]
