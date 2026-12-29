"""Behavioural reference model of the Sharp SM5A (KB1013VK1-2) MCU.

Translated from MAME's sm510 core (sm510base, sm510op, sm500op, sm5a), copyright hap, BSD-3-Clause, see LICENSES/BSD-3-Clause.txt.

Rewritten from C++ so that the transistor-level netlist extracted
from the die photos can be checked against a known-good machine.

    from sm5a_emu import SM5A, rom_from_bits
    rom = rom_from_bits("chip/rom/rom_bits.npy")      # 0x740 bytes
    cpu = SM5A(rom); cpu.reset(); cpu.run_ticks(32768) # one second of 32.768 kHz

ROM decode (see PROGRESS.md, section "Расшифровка ПЗУ"):
  * cell = transistor present -> bit 1;
  * bit group g (chains 30g..30g+29, left to right) -> data bit g;
  * within a group, chain j = 16 is a reference column without cells; the other 29 chains are
    pages, mapped by PAGE_OF_COLUMN: page pairs (2k, 2k+1) sit in Gray-code order 0,1,3,2,6,7,5,4
    in the left half and mirrored (8,9,11,10,14,13,12) in the right half, every other pair swapped;
  * row r (top to bottom) -> PL = r (binary order); the 64th row, PL 0x3f (the stuck LFSR state,
    unreachable), holds 0x80 in every page.
"""
import numpy as np

DIGITS = [0xe, 0x0, 0xc, 0x8, 0x2, 0xa, 0xe, 0x2, 0xe, 0xa, 0x0, 0x0, 0x2, 0xa, 0x2, 0x2,
          0xb, 0x9, 0x7, 0xf, 0xd, 0xe, 0xe, 0xb, 0xf, 0xf, 0x4, 0x0, 0xd, 0xe, 0x4, 0x0]
DATA_COLUMNS = [j for j in range(30) if j != 16]
# column j (chain index inside a bit group) -> page; found from the code (reset vector at page 15,
# sound routines at page 11, display at page 14, long-call targets) and checked by emulation
PAGE_OF_COLUMN = {1: 0, 0: 1, 2: 2, 3: 3, 6: 4, 7: 5, 5: 6, 4: 7, 14: 8, 15: 9, 13: 10, 12: 11,
                  9: 12, 8: 13, 10: 14, 11: 15, 28: 16, 29: 17, 27: 18, 26: 19, 23: 20, 22: 21,
                  24: 22, 25: 23, 18: 24, 17: 25, 19: 26, 20: 27, 21: 28}


def rom_from_bits(path_or_array, page_of_column=None):
    b = np.load(path_or_array) if isinstance(path_or_array, str) else np.asarray(path_or_array)
    b = b.astype(np.int32)
    pmap = page_of_column or PAGE_OF_COLUMN
    rom = bytearray(0x740)
    for j, page in pmap.items():
        for r in range(b.shape[0]):
            v = 0
            for g in range(8):
                v |= int(b[r, 30 * g + j]) << g
            rom[page * 64 + r] = v
        if b.shape[0] == 63: rom[page * 64 + 63] = 0x80      # PL 0x3f row: TR 00 in every page
    return bytes(rom)


def lfsr_next(pl):
    return (0 if ((pl >> 1 ^ pl) & 1) else 0x20) | (pl >> 1 & 0x1f)


class SM5A:
    O_PINS = 9

    def __init__(self, rom, trs_field=1):
        self.rom = bytes(rom) + bytes(max(0, 0x740 - len(rom)))
        self.trs_field = trs_field   # TRS page = trs_field*16: MAME SM5A uses 1, SM500 uses 0
        self.ram = [0] * 0x80
        self.k = 0            # K1-K4 input
        self.ba = 1           # alpha pin (pull-up)
        self.b = 1            # beta pin (pull-up)
        self.trace = None     # optional callback(pc, op)
        self.div = 0
        self.ticks = 0
        self.reset()

    # ---------------------------------------------------------------- memory
    def rom_r(self, pc):
        pc &= 0x7ff
        if pc >= 0x700: pc = 0x700 | (pc & 0x3f)
        return self.rom[pc]

    @staticmethod
    def ram_addr(bm, bl):
        a = ((bm << 4) | bl) & 0x7f
        if (a & 0xf) > 0xc: a &= 0x7c
        if a >= 0x50: a = 0x40 | (a & 0xf)
        return a

    def ram_r(self):
        return self.ram[self.ram_addr(self.bm, self.bl)] & 0xf

    def ram_w(self, v):
        self.ram[self.ram_addr(self.bm, self.bl)] = v & 0xf

    # ---------------------------------------------------------------- state
    def reset(self):
        self.pc = self.prev_pc = 0
        self.op = self.prev_op = 0
        self.param = 0
        self.acc = self.bl = self.bm = self.c = 0
        self.skip = False
        self.halt = False
        self.stack = 0
        self.cb = 0
        self.rsub = False
        self.mx = 0
        self.ox = [0] * self.O_PINS
        self.o = [0] * self.O_PINS
        self.bp = 1
        self.r = 0
        self.gamma = 0
        self.ext_wakeup = False
        self.illegal = 0
        self.do_branch(0, 0xf, 0)            # reset vector
        self.prev_pc = self.pc
        self.stack = self.pc                 # push_stack
        self.div &= 0x3f                     # IDIV (SM500 flavour)
        self.gamma = 1
        self.r = 0xf

    def do_branch(self, pu, pm, pl):
        self.pc = ((pu << 10) | (pm << 6 & 0x3c0) | (pl & 0x3f)) & 0x7ff

    def get_su(self):
        return self.stack >> 6 & 0xf

    def set_su(self, su):
        self.stack = (self.stack & ~0x3c0) | (su << 6 & 0x3c0)

    def increment_pc(self):
        self.pc = (self.pc & ~0x3f) | lfsr_next(self.pc & 0x3f)

    def get_digit(self):
        sel = self.bp >> 3 & 1
        return DIGITS[sel << 4 | self.acc] | ((0 if sel else 1) & self.mx)

    def shift_w(self):
        for i in range(self.O_PINS - 1):
            self.ox[i] = self.ox[i + 1]

    # ---------------------------------------------------------------- timing
    def tick(self, n):
        for _ in range(n):
            self.div = (self.div + 1) & 0x7fff
            if self.div == 0: self.gamma = 1
        self.ticks += n

    def step(self):
        """one machine cycle (or an idle cycle when halted); returns ticks used"""
        if self.halt:
            if self.ext_wakeup or self.gamma:
                self.halt = False
                self.cb = 0
                self.do_branch(0, 0, 0)       # wakeup vector
                self.tick(2)
                return 2
            self.tick(2)
            return 2
        self.prev_op, self.prev_pc = self.op, self.pc
        self.op = self.rom_r(self.pc)
        self.increment_pc()
        cyc = 1
        if self.op in (0x5e, 0x5f):
            self.param = self.rom_r(self.pc)
            self.increment_pc()
            cyc = 2
        if self.skip:
            self.skip = False
            self.op = 0
        else:
            if self.trace: self.trace(self.prev_pc, self.op)
            self.execute()
        self.tick(2 * cyc)
        return 2 * cyc

    def run_ticks(self, n):
        end = self.ticks + n
        while self.ticks < end:
            self.step()

    # ---------------------------------------------------------------- opcodes
    def execute(self):
        op = self.op
        hi = op & 0xf0
        if hi == 0x20:                                   # LAX
            if (op & ~0xf) != (self.prev_op & ~0xf): self.acc = op & 0xf
        elif hi == 0x30:                                 # ADX
            self.acc += op & 0xf
            self.skip = (op & 0xf) != 10 and (self.acc & 0x10) != 0
            self.acc &= 0xf
        elif hi == 0x40:                                 # LB (SM500)
            self.bm = op & 3
            self.bl = (op >> 2 & 3) | (8 if (op & 0xc) else 0)
        elif hi == 0x70:                                 # SSR
            self.set_su(op & 0xf)
        elif op >= 0xc0:                                 # TRS
            if not self.rsub:
                self.rsub = True
                su = self.get_su()
                self.stack = self.pc
                self.do_branch(self.trs_field, 0, op & 0x3f)
                if (self.prev_op & 0xf0) == 0x70:
                    self.do_branch(self.cb, su, self.pc & 0x3f)
            else:
                self.pc = (self.pc & ~0xff) | (op << 2 & 0xc0) | (op & 0xf)
        elif op >= 0x80:                                 # TR
            self.pc = (self.pc & ~0x3f) | (op & 0x3f)
            if not self.rsub:
                self.do_branch(self.cb, self.get_su(), self.pc & 0x3f)
        else:
            q = op & 0xfc
            if q == 0x04: self.ram_w(self.ram_r() & ~(1 << (op & 3)))          # RM
            elif q == 0x0c: self.ram_w(self.ram_r() | (1 << (op & 3)))         # SM
            elif q == 0x10: self.op_exc()                                       # EXC
            elif q == 0x14: self.op_exc(); self.op_incb()                       # EXCI
            elif q == 0x18:                                                     # LDA
                self.acc = self.ram_r(); self.bm ^= op & 3
            elif q == 0x1c: self.op_exc(); self.op_decb()                       # EXCD
            elif q == 0x54: self.skip = (self.ram_r() & (1 << (op & 3))) != 0   # TMI
            else: self.execute_single(op)

    def op_exc(self):
        a = self.acc
        self.acc = self.ram_r()
        self.ram_w(a)
        self.bm ^= self.op & 3

    def op_incb(self):
        self.bl = (self.bl + 1) & 0xf
        self.skip = self.bl == 8

    def op_decb(self):
        self.bl = (self.bl - 1) & 0xf
        self.skip = self.bl == 0xf

    def execute_single(self, op):
        if op == 0x00: pass                                           # SKIP
        elif op == 0x01: self.r = self.acc                            # ATR
        elif op == 0x02: self.bm |= 4                                 # SBM
        elif op == 0x03: self.bp = self.acc                           # ATBP
        elif op == 0x08: self.acc = (self.acc + self.ram_r()) & 0xf   # ADD
        elif op == 0x09:                                              # ADD11 (ADDC)
            self.acc += self.ram_r() + self.c
            self.c = self.acc >> 4 & 1
            self.skip = self.c == 1
            self.acc &= 0xf
        elif op == 0x0a: self.acc ^= 0xf                              # COMA
        elif op == 0x0b: self.acc, self.bl = self.bl, self.acc        # EXBLA
        elif op == 0x50: self.skip = self.ba != 0                     # TAL
        elif op == 0x51: self.skip = self.b != 0                      # TB
        elif op == 0x52: self.skip = not self.c                       # TC
        elif op == 0x53: self.skip = self.acc == self.ram_r()         # TAM
        elif op == 0x58:                                              # TIS
            self.skip = not self.gamma
            self.gamma = 0
        elif op == 0x59:                                              # PTW
            self.o[8] = self.ox[8]; self.o[7] = self.ox[7]
        elif op == 0x5a: self.skip = self.acc == 0                    # TA0
        elif op == 0x5b: self.skip = self.acc == self.bl              # TABL
        elif op == 0x5c: self.o = list(self.ox)                       # TW
        elif op == 0x5d:                                              # DTW
            self.shift_w(); self.ox[8] = self.get_digit()
        elif op == 0x5f:                                              # LBL
            self.bl = self.param & 0xf
            self.bm = (self.param & 0x7f) >> 4
        elif op == 0x5e:
            if self.param == 0x00: self.halt = True                   # CEND
            elif self.param == 0x04: self.acc = self.div >> 11 & 0xf  # DTA
            else: self.illegal += 1
        elif op == 0x60: self.bp ^= 8                                 # COMCN
        elif op == 0x61:                                              # PDTW
            self.ox[7] = self.ox[8]; self.ox[8] = self.get_digit()
        elif op == 0x62: self.shift_w(); self.ox[8] = self.acc & 7    # WR
        elif op == 0x63: self.shift_w(); self.ox[8] = self.acc | 8    # WS
        elif op == 0x64:                                              # INCB
            self.op_incb()
        elif op == 0x65: self.div &= 0x3f                             # IDIV
        elif op == 0x66: self.c = 0                                   # RC
        elif op == 0x67: self.c = 1                                   # SC
        elif op == 0x68: self.mx = 0; self.acc = 0                    # RMF
        elif op == 0x69: self.mx = 1                                  # SMF
        elif op == 0x6a: self.acc = self.k & 0xf                      # KTA
        elif op == 0x6b: self.bm &= ~4                                # RBM
        elif op == 0x6c: self.op_decb()                               # DECB
        elif op == 0x6d: self.cb ^= 1                                 # COMCB
        elif op == 0x6e:                                              # RTN0
            self.pc = self.stack & 0x7ff; self.rsub = False
        elif op == 0x6f:                                              # RTN1
            self.pc = self.stack & 0x7ff; self.rsub = False; self.skip = True
        else:
            self.illegal += 1

    # ---------------------------------------------------------------- display
    def segments(self):
        """LCD state: H1 row from W, H2 row from W' (2 x 9 groups x 4 bits); blank if BP bit 0 is 0"""
        if not (self.bp & 1): return [[0] * self.O_PINS, [0] * self.O_PINS]
        return [list(self.o), list(self.ox)]


MNEM = {0x00: "SKIP", 0x01: "ATR", 0x02: "SBM", 0x03: "ATBP", 0x08: "ADD", 0x09: "ADDC", 0x0a: "COMA",
        0x0b: "EXBLA", 0x50: "TAL", 0x51: "TB", 0x52: "TC", 0x53: "TAM", 0x58: "TIS", 0x59: "PTW",
        0x5a: "TA0", 0x5b: "TABL", 0x5c: "TW", 0x5d: "DTW", 0x60: "COMCN", 0x61: "PDTW", 0x62: "WR",
        0x63: "WS", 0x64: "INCB", 0x65: "IDIV", 0x66: "RC", 0x67: "SC", 0x68: "RMF", 0x69: "SMF",
        0x6a: "KTA", 0x6b: "RBM", 0x6c: "DECB", 0x6d: "COMCB", 0x6e: "RTN", 0x6f: "RTNS"}


def disasm(op, param=None):
    hi, q = op & 0xf0, op & 0xfc
    if hi == 0x20: return f"LAX {op & 0xf:X}"
    if hi == 0x30: return f"ADX {op & 0xf:X}"
    if hi == 0x40: return f"LB {op & 0xf:X}"
    if hi == 0x70: return f"SSR {op & 0xf:X}"
    if op >= 0xc0: return f"TRS {op & 0x3f:02X}"
    if op >= 0x80: return f"TR {op & 0x3f:02X}"
    names = {0x04: "RM", 0x0c: "SM", 0x10: "EXC", 0x14: "EXCI", 0x18: "LDA", 0x1c: "EXCD", 0x54: "TM"}
    if q in names: return f"{names[q]} {op & 3}"
    if op == 0x5f: return f"LBL {param:02X}" if param is not None else "LBL"
    if op == 0x5e: return {0: "CEND", 4: "DTA"}.get(param, f"?5E {param}")
    return MNEM.get(op, f"?{op:02X}")
