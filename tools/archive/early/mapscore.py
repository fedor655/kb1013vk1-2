import sys, json, numpy as np
sys.path.insert(0, sys.argv[2])
from sm5a_emu import SM5A, rom_from_bits, lfsr_next
bits = np.load(sys.argv[1]); maps = json.load(open(sys.argv[3])); NT = int(sys.argv[4]); TFS = [int(x) for x in (sys.argv[5] if len(sys.argv) > 5 else "1,0").split(",")]
B = np.zeros((64, 30), np.int32)
for g in range(8): B[:63, :] |= bits.astype(np.int32)[:, 30 * g:30 * g + 30] << g
def params_of(j):
    ps = set(); pl = 0; i = 0
    while i < 63:
        op = int(B[pl, j]); nx = lfsr_next(pl)
        if op in (0x5e, 0x5f): ps.add(nx); nx = lfsr_next(nx); i += 2
        else: i += 1
        pl = nx
    return ps
PAR = {j: params_of(j) for j in range(30)}
res = []
for mi, key in enumerate(maps):
    pm = {j: p for p, j in enumerate(key)}
    colof = {p: j for p, j in enumerate(key)}
    for tf in TFS:
        cpu = SM5A(rom_from_bits(bits, pm), trs_field=tf)
        st = {"pcs": set(), "bad": 0, "halts": 0, "out": 0, "rtn0": 0}
        def tr(pc, op, st=st, cpu=cpu):
            st["pcs"].add(pc)
            pg = (pc >> 6) & 31
            if pg > 28: pg = 28
            if (pc & 0x3f) in PAR[colof[pg]]: st["bad"] += 1
            if op in (0x5c, 0x59, 0x5d, 0x61, 0x62, 0x63): st["out"] += 1
            if op == 0x5e and cpu.param == 0: st["halts"] += 1
        cpu.trace = tr
        try:
            cpu.run_ticks(NT)
        except Exception as e:
            st["bad"] += 1000
        disp = "".join(f"{x:X}" for x in cpu.o) + "/" + "".join(f"{x:X}" for x in cpu.ox)
        res.append((len(st["pcs"]), st["halts"], st["out"], st["bad"], cpu.illegal, mi, tf, disp))
res.sort(key=lambda r: -r[0])
for r in res[:25]: print(f"cov {r[0]:4d} halts {r[1]:3d} out {r[2]:5d} badparam {r[3]:4d} illegal {r[4]:3d} map#{r[5]:3d} trs{r[6]} disp {r[7]}")
print("...")
import collections
print("trs1 best cov", max(r[0] for r in res if r[6] == 1), " trs0 best cov", max(r[0] for r in res if r[6] == 0))
