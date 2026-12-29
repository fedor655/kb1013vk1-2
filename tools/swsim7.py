"""Python front end of the switch-level simulator core v7 (the model of v6 with a shorter question) (swsim7.dll): fights between drivers are solved as a
resistive network, per-node toggle counters, a log of fighting groups.

    from swsim7 import Chip
    c = Chip("chip_netlist.json", vdd=[0], gnd=[1, 721])
    c.drive(net, 1); c.settle(); c.get(net)
"""
import os, json, ctypes
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
_lib = ctypes.CDLL(os.path.join(HERE, "swsim7.dll"))
_ip = ctypes.POINTER(ctypes.c_int)
_fp = ctypes.POINTER(ctypes.c_float)
_lib.sim_init.argtypes = [ctypes.c_int, ctypes.c_int, _ip, _ip, _ip, _ip, _fp]
_lib.sim_drive.argtypes = [ctypes.c_int, ctypes.c_int]
_lib.sim_get.argtypes = [ctypes.c_int]
_lib.sim_settle.argtypes = [ctypes.c_int]
_lib.sim_set_cap.argtypes = [ctypes.c_int, ctypes.c_float]
_lib.sim_set_delay.argtypes = [ctypes.c_int, ctypes.c_int]
_lib.sim_pending.argtypes = [ctypes.c_void_p, ctypes.c_int]
_lib.sim_set_cond.argtypes = [ctypes.c_int, ctypes.c_float]
_lib.sim_conflicts.restype = ctypes.c_longlong
_lib.sim_last_iterations.restype = ctypes.c_longlong
_lib.sim_get_all.argtypes = [ctypes.c_void_p]
_lib.sim_set_all.argtypes = [ctypes.c_void_p]
_lib.sim_get_toggles.argtypes = [ctypes.c_void_p]
_lib.sim_set_conflict_log.argtypes = [ctypes.c_void_p, ctypes.c_int]


class Chip:
    def __init__(self, netlist, vdd=None, gnd=None, cond=None, cap=None, skip=(), delay=None):
        """netlist: path or dict. vdd / gnd: rail nets (default: nets named VDD / VSS).
        cond: {transistor id: conductance} (default n 2.5, p 1). cap: {net: capacitance} (default 1).
        skip: transistor ids to leave out. delay: {net: time units} (default 4..7)."""
        nl = json.load(open(netlist)) if isinstance(netlist, str) else netlist
        skip = set(skip)
        T = [t for t in nl["transistors"] if t["g"] is not None and t["type"] in ("n", "p")
             and t["s"] is not None and t["d"] is not None and t["id"] not in skip]
        if vdd is None: vdd = [int(n) for n, v in nl["nets"].items() if v.get("name") == "VDD"]
        if gnd is None: gnd = [int(n) for n, v in nl["nets"].items() if v.get("name") == "VSS"]
        # a transistor whose gate is tied to one of its own sides is a diode: it passes current one way only.  p: the other side is pulled
        # down while the gate line is 0, a 1 on the gate line never gets through (n: the other way round).  So the tied side is put on the rail.
        for i, t in enumerate(T):
            if t["g"] not in (t["s"], t["d"]) or t["s"] == t["d"] or t["g"] in vdd or t["g"] in gnd: continue
            k = "s" if t["g"] == t["s"] else "d"; o = t["d"] if k == "s" else t["s"]
            if o in (vdd if t["type"] == "p" else gnd): continue               # a load at its own supply: keeps pulling its net to that supply
            T[i] = dict(t); T[i][k] = (gnd if t["type"] == "p" else vdd)[0]
        self.T = T
        # cells of the ROM array: p transistors between two strips, gated by the 64 word lines -> one 64-bit mask per pair of strips
        wls = {f"ROM_WL{i}": i for i in range(64)}; wn = {int(k): wls[v["name"]] for k, v in nl["nets"].items() if v.get("name") in wls}; cells, rest = [], []
        for t in T: (cells if t.get("tile") == "ROM" and t["type"] == "p" and t["g"] in wn and t["s"] != t["d"] and not {t["s"], t["d"]} & (set(vdd) | set(gnd)) else rest).append(t)
        full = T; T = rest
        nets = sorted({t[k] for t in full for k in ("g", "s", "d")} | set(vdd) | set(gnd))
        self.idx = {n: i for i, n in enumerate(nets)}
        self.net = np.array(nets)
        arr = lambda key: (ctypes.c_int * len(T))(*[self.idx[t[key]] for t in T])
        types = (ctypes.c_int * len(T))(*[1 if t["type"] == "n" else 0 for t in T])
        cv = [(cond or {}).get(t["id"], 2.5 if t["type"] == "n" else 1.0) for t in T]
        _lib.sim_init(len(nets), len(T), types, arr("g"), arr("s"), arr("d"), (ctypes.c_float * len(T))(*cv))
        if cells:
            M = {}
            for t in cells: k = tuple(sorted((self.idx[t["s"]], self.idx[t["d"]]))); M[k] = M.get(k, 0) | 1 << wn[t["g"]]
            K = sorted(M); wl = [-1] * 64
            for n, i in wn.items(): wl[i] = self.idx.get(n, -1)
            _lib.sim_rom(len(K), (ctypes.c_int * len(K))(*[k[0] for k in K]), (ctypes.c_int * len(K))(*[k[1] for k in K]), (ctypes.c_uint64 * len(K))(*[M[k] for k in K]), (ctypes.c_int * 64)(*wl), ctypes.c_float((cond or {}).get(cells[0]["id"], 1.0)))
        for n, c in (cap or {}).items():
            if n in self.idx: _lib.sim_set_cap(self.idx[n], float(c))
        for n, d in (delay or {}).items():
            if n in self.idx: _lib.sim_set_delay(self.idx[n], int(d))
        self.vdd, self.gnd = list(vdd), list(gnd)
        for n in self.vdd: self.drive(n, 1)
        for n in self.gnd: self.drive(n, 0)
        self._clog = np.zeros(1 << 16, np.int32)
        _lib.sim_set_conflict_log(self._clog.ctypes.data, len(self._clog))
        self.settle(100000)

    def drive(self, net, v):            # v = 0/1, None to release
        if net in self.idx: _lib.sim_drive(self.idx[net], -1 if v is None else int(v))

    def get(self, net):
        return _lib.sim_get(self.idx[net]) if net in self.idx else None

    def settle(self, max_iter=10000):
        return _lib.sim_settle(max_iter) == 0

    def pending(self):                 # nets that still wait for a change (an oscillation shows here)
        buf = np.zeros(4096, np.int32); k = _lib.sim_pending(buf.ctypes.data, len(buf)); return [int(self.net[i]) for i in buf[:k]]

    def iterations(self): return _lib.sim_last_iterations()

    def state(self):
        buf = np.zeros(len(self.net), np.uint8)
        _lib.sim_get_all(buf.ctypes.data); return buf

    def set_state(self, buf):
        _lib.sim_set_all(np.ascontiguousarray(buf, np.uint8).ctypes.data)

    def toggles(self):
        buf = np.zeros(len(self.net), np.uint32)
        _lib.sim_get_toggles(buf.ctypes.data); return buf

    def reset_toggles(self): _lib.sim_reset_toggles()

    def conflict_log(self, reset=True):
        n = _lib.sim_conflict_log_count()
        out = [int(self.net[i]) for i in self._clog[:n]]
        if reset: _lib.sim_set_conflict_log(self._clog.ctypes.data, len(self._clog))
        return out

    @staticmethod
    def conflicts(): return _lib.sim_conflicts()
