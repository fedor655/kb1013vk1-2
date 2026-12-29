P = "D:/kb1013vk1-2/tools/egraph.py"
s = open(P, encoding="utf-8").read()
s = s.replace('''    CP = [dict(x=c_[0], y=c_[1], type=c_[2], g=G(c_[3]), to=G(c_[4])) for c_ in D.get("caps", [])]
''', '''    CP = [dict(x=c_[0], y=c_[1], type=c_[2], g=G(c_[3]), to=G(c_[4])) for c_ in D.get("caps", [])]
    size_ = window_sizes(work)               # "win": [width in x, width in y, area] of the thin-oxide window, px (None = not found)
    for q_ in T + CP: q_["win"] = size_(q_["x"], q_["y"])
''')
s = s.replace('''def write_netlist(work, D):
''', '''def window_sizes(work):
    """size(x, y) -> [width in x, width in y, area] of the closed bright window there (strips.npy, strips_hi.npy)"""
    M = []
    for f in ("strips", "strips_hi"):
        if os.path.exists(os.path.join(work, f + ".npy")):
            M.append((np.load(os.path.join(work, f + ".npy"), mmap_mode="r"), np.load(os.path.join(work, f + "_info.npz"))["st"]))

    def size(x, y):
        xi, yi = int(round(x)), int(round(y))
        for S, st in M:
            v = np.asarray(S[max(0, yi - 1):yi + 2, max(0, xi - 1):xi + 2]).ravel(); v = v[v > 0]
            if not len(v): continue
            a, b, w, h, n = (int(q) for q in st[int(np.bincount(v).argmax())])
            if n < 6000 and min(w, h) <= 40: return [w, h, n]
        return None
    return size


def write_netlist(work, D):
''', 1)
open(P, "w", encoding="utf-8").write(s)
