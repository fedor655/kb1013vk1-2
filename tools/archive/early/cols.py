# compact listings of given columns from cols_all.txt
import re, sys
txt = open(sys.argv[1], encoding="utf-8").read()
blocks = re.split(r"=== column j=(\d+)\n", txt)[1:]
cols = {int(blocks[i]): blocks[i+1] for i in range(0, len(blocks), 2)}
for j in map(int, sys.argv[2].split(",")):
    out = []
    for line in cols[j].splitlines():
        m = re.match(r"\s+([0-9A-F]{2}): ([0-9A-F]{2})\s+(.*?)\s*(\(weak.*)?$", line)
        if not m: continue
        st, op, t, weak = m.groups()
        if t == "(param)": continue
        out.append(f"{st}:{t}{'?' if weak else ''}")
    print(f"--- j{j:02d}")
    for k in range(0, len(out), 8): print("   " + " | ".join(out[k:k+8]))
