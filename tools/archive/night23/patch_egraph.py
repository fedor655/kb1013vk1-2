P = "D:/kb1013vk1-2/tools/"
s = open(P + "strips.py", encoding="utf-8").read()
s = s.replace("    skip(edge) -> True for links that will be removed later (false contacts, dropped pieces).  Returns the three counts.\"\"\"",
              "    skip: bool per edge, links that will be removed later (false contacts, dropped pieces).  Returns the three counts.\"\"\"")
s = s.replace('''    for e in g.E:
        if int(e[2]) in (8, 9, 10, 11) or (skip and skip(e)): continue        # conditional links are judged later
''', '''    for i, e in enumerate(g.E):
        if int(e[2]) in (8, 9, 10, 11) or (skip is not None and skip[i]) or e[0] in halo or e[1] in halo: continue   # 8..11: judged later
''')
open(P + "strips.py", "w", encoding="utf-8").write(s)
s = open(P + "egraph.py", encoding="utf-8").read()
a = s.index("        n_st = strips_.fill_terminals(TR, g, work)\n"); b = s.index("    # Transistor types by the colour around the gate.  extract.py types")
s = s[:a] + '''        halo_ = {g.id[k_]: v_ for d_ in (strips_.halos(work, tiles, lab1_), strips_.never_closed(work, tiles, lab1_)) for k_, v_ in d_.items() if k_ in g.id}
        E_ = np.array(g.E, np.float64).reshape(-1, 5); skip_ = np.zeros(len(E_), bool)      # links that go later (see "cross", "gatewin", "cut_edges", "drop_pieces")
        for x_, y_, r_, *_ in list(G_.get("cross", [])) + list(G_.get("gatewin", [])):
            skip_ |= np.isin(E_[:, 2], (0, 8, 9)) & ((E_[:, 3] - x_) ** 2 + (E_[:, 4] - y_) ** 2 <= r_ * r_)
        for k_, x_, y_, r_, *_ in G_.get("cut_edges", []):
            skip_ |= ((E_[:, 2] == KINDS.index(k_)) if k_ != "*" else True) & ((E_[:, 3] - x_) ** 2 + (E_[:, 4] - y_) ** 2 <= r_ * r_)
        gone_ = [g.id[k_] for k_ in (elem_at(*d_[:3]) for d_ in G_.get("drop_pieces", [])) if k_ in g.id]
        skip_ |= np.isin(E_[:, 0], gone_) | np.isin(E_[:, 1], gone_)
        n_st = strips_.fill_terminals(TR, g, work, skip=skip_, halo=set(halo_) | set(gone_), log=problems)
        n_sp, n_sc, msg_ = strips_.tie_strip_nodes(work, tiles, lab1_, g, elem_at)
        problems.extend(msg_)
        problems.append(f"info: strips beside the windows: {n_st[0]} missing sources / drains, {n_st[1]} reflections replaced, {n_st[2]} scraps tied; "
                        f"{n_sp} pieces and {n_sc} contacts tied to the strips used")
        print(f"strip nodes: {n_st[0]} terminals filled, {n_st[1]} reflections replaced, {n_st[2]} scraps tied; {n_sp} pieces, {n_sc} contacts tied")
        sl_, span_ = strips_.links(work, tiles, lab1_, wp_)
        for a_, b_, x_, y_ in sl_: g.edge(a_, b_, KINDS.index("strip"), float(x_), float(y_))
        problems.append(f"info: strips: {len(sl_)} piece links inside closed strips, {len(span_)} pieces span two strips")
        term_ = {t_[q_] for t_ in TR for q_ in (5, 6)}; n_h = 0
        for i_, v_ in halo_.items():
            if i_ in term_: problems.append(f"halo piece {g.key[i_]} is a source / drain: kept"); continue
            halo_nodes.add(i_); n_h += 1
        problems.append(f"info: halos: {n_h} reflections dropped")
        print(f"strips: {len(sl_)} links; halos dropped: {n_h}")
''' + s[b:]
open(P + "egraph.py", "w", encoding="utf-8").write(s)
