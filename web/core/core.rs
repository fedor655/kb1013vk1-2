//! Switch-level simulator core of the KB1013VK1-2 netlist for the browser (the model of tools/swsim7.c) plus the handheld around the chip: the
//! oscillator, the button matrix on the R / K pads, the LCD glass on the 36 segment pads and H1 / H2, the piezo on R1.
//!
//! The model.  Nets carry 0/1; a transistor conducts when its gate is 1 (n) or 0 (p).  Nets joined by conducting transistors take the value of
//! the supplies they reach (a fight is solved as a network of resistors) or keep their charge.  A net with gates on it changes after its own
//! delay, a change that no longer holds by then is dropped; a net without gates follows at once.
//!
//! Cut at the supplies, the chip falls apart into about a thousand islands of transistors that talk to each other only through gates.  Where the
//! nets of an island are going depends only on its inputs and on the present values of its own nets.  The first version of this core asked every
//! island about every change of an input and remembered all answers in large tables; it spent its time waiting for memory.  This one gives exactly
//! the same values at every moment, but it
//!
//!  1. does not ask when the answer cannot change.  If nothing in an island is on its way and nothing fights there, a transistor that stops
//!     conducting changes nothing (what falls apart keeps its level), and one that starts to conduct changes something only if its two ends are
//!     going to different levels.  Two bytes tell that: two of three questions are not asked at all, and none of them would have changed anything.
//!  2. carries out inverters directly.  Half of all changes are their outputs.
//!  3. keeps tables only for small islands (up to 12 bits: a direct one, filled in when a question comes for the first time).
//!  4. works out the larger islands anew every time, all nets at once.  The nets are numbered along the chains of transistors, one bit for every net
//!     and one for every link to the next net of the chain; the levels of the two supplies then run along all chains together by one addition (the
//!     carry) and a few shifts.  Links beside the chains are gathered in stars: a net with its leaves.  That takes a few hundred
//!     instructions, two or three thousand for the program memory with its 257 nets, and hardly any memory.
//!  5. lets the 63 word lines of the program memory travel as one change with a mask: they are more than a quarter of all changes of wires.
//!
//! The order.  When two changes meet in the same moment, the first one wins, so the order of changes inside a moment is a part of the model: it is the
//! order in which the islands were touched, the last one first.  Here every change gets a rank when it sets out (the rank of the first touch of its
//! island since the last look + the number of the island) and takes its place in the list of its moment by that rank.  So islands may be looked at
//! in any order, or not at all.
//!
//! Hard cases (a fight that ends close to the middle, charges that are nearly equal) and islands that somebody forces from outside go the old way:
//! compute() walks through the island transistor by transistor.  It is the reference; with --cfg check every look is compared with it.
//!
//! Build: rustc --edition 2021 --target wasm32-unknown-unknown -C opt-level=3 -C panic=abort -C lto=fat -C target-feature=+simd128,+bulk-memory
//!        --crate-type cdylib -o ../core.wasm core.rs
#![no_std]
#![allow(static_mut_refs, clippy::missing_safety_doc, unexpected_cfgs)]
use core::arch::wasm32::{self as w, i32x4_add, i32x4_eq, i64x2_add, i64x2_eq, i64x2_shuffle, u32x4_shr, u64x2, u64x2_extract_lane, u64x2_shr, u64x2_splat};
use core::arch::wasm32::{v128, v128_and, v128_andnot, v128_any_true, v128_or, v128_xor};
#[panic_handler]
fn panic(_: &core::panic::PanicInfo) -> ! { w::unreachable() }

static mut TOP: usize = 0;
#[no_mangle]
pub unsafe extern "C" fn alloc(n: usize) -> *mut u8 {                    // memory is never given back; blocks begin at a cache line
    if TOP == 0 { TOP = w::memory_size(0) * 65536; }
    let p = (TOP + 63) & !63; TOP = p + n; let have = w::memory_size(0) * 65536;
    if TOP > have && w::memory_grow(0, (TOP - have + 65535) / 65536) == usize::MAX { w::unreachable() }
    core::ptr::write_bytes(p as *mut u8, 0, n); p as *mut u8
}
unsafe fn arr<T>(n: usize) -> *mut T { alloc((n + 2) * core::mem::size_of::<T>()) as *mut T }
macro_rules! g { ($p:expr, $i:expr) => { *$p.add($i as usize) } }
macro_rules! st { ($($n:ident : $t:ty),* $(,)?) => { $(static mut $n: *mut $t = core::ptr::null_mut();)* } }
// two plain arrays at fixed addresses (that saves an addition at every access):
// t!(x) = where net x is going, 0 or 1; the nets of a one-word island have their bytes in a block of 64, TX says where: tn!(n)
// v!(n) = the value of net n as two bytes, "it is 0" and "it is 1": v!(n) >> 8 is the value, ^ 0x101 turns it over
macro_rules! t { ($i:expr) => { *(core::ptr::addr_of_mut!(T) as *mut u8).add($i as usize) } }
macro_rules! tn { ($n:expr) => { t!(g!(TX, $n)) } }
macro_rules! v { ($i:expr) => { *(core::ptr::addr_of_mut!(VV) as *mut u16).add($i as usize) } }
static mut T: [u8; 66200] = [0; 66200]; static mut VV: [u16; 66200] = [0; 66200];

#[derive(Clone, Copy)] #[repr(C)] struct Tr { g: u32, a: u32, b: u32, c: f32, ty: u32 }
/// a net.  On its way: next = the next one in the list of the same moment, slot = that moment, key = its rank there.  tog = how often it has changed,
/// us = what it does when it goes to 0 and when it goes to 1, isl = its island, dly = its delay, pm = what it adds to p of its island while it is on
/// its way, vw, vb = the word and the bit of its island that hold its value, fl = the flags PEND.. below
#[derive(Clone, Copy)] #[repr(C)] struct Node { next: u16, slot: u16, key: u32, tog: u32, vw: *mut u64, us: [*mut List; 2], isl: u16, dly: u16, pm: u16, vb: u8, fl: u8 }
/// an island as the changes see it.  s = its string: the values of its inputs (small ones: of inputs and nets), p = its nets that are on their way
/// (small ones: their bits, others: how many) and the high bits HOTF and ODD, first = the rank of the first touch since the last look, tab = its
/// table or its masks, kind = how it works, care = it stands in the line CQ
#[derive(Clone, Copy)] #[repr(C)] struct Isl { s: [u64; 2], p: u32, first: u32, tab: *mut u16, kind: u8, care: u8 }
/// what is needed only when an island is built or walked through: nn nets LND[nd0..], ntr transistors LTR[tr0..] in the order of their gates, GS[gs0..] =
/// where the transistors of every input begin (those that conduct at 0, then those at 1), ni inputs LIN[in0..] with their places INB[in0..] in the string,
/// kw = words of the whole question, kind = how it works when nothing is wrong with it, thick = which of two layouts, odd = somebody has forced one of its
/// nets, cuts = how many of its transistors are broken, block = its memory (room bytes)
#[derive(Clone, Copy)] #[repr(C)] struct Cold {
    nn: u32, nd0: u32, tr0: u32, ntr: u32, gs0: u32, in0: u32, ni: u32, kw: u32, kind: u8, thick: u8, odd: bool, cuts: u32, tab: *mut u16, block: *mut u8, room: usize
}
/// what a wire does when it goes to 0 (or to 1): nv inverters turn over (the numbers of their outputs stand right behind this), uses u..e in islands, uses e..f
/// in the second word of the string of wide islands or with several pairs there
#[derive(Clone, Copy)] #[repr(C)] struct List { u: *mut Use, e: *mut Use, f: *mut Use, nv: u32 }
/// a use: bit b in the string of island i (number k) turns over, and nets x and y (places in T) are joined.  Something can happen only if they are going to
/// different levels.  more: 1 = the next use belongs to the same input (it joins several pairs), 2 = this input is a supply that moves
#[derive(Clone, Copy)] #[repr(C)] struct Use { i: *mut Isl, x: u16, y: u16, k: u16, b: u8, more: u8 }

/// a link, while an island is being built: net a and net b of the island (or a supply, b >= SUP) with transistors between them; mn, mp = the inputs that open
/// it at 1 and at 0, n = how many transistors there are, nb = how many there were before any was broken, seen = the last gate that was counted, next = the next link of net a, cl = its last
/// transistor, fix = it always conducts, used = where it went
#[derive(Clone, Copy)] #[repr(C)] struct Link { a: u32, b: u32, mn: [u64; 2], mp: [u64; 2], n: u32, nb: u32, seen: u32, next: u32, cl: u32, fix: bool, used: u8 }
/// the transistors of a link with the same gate as one: c = conductance, j = place of the gate in the string (255: conducts always), ty = conducts at this level, next = the one before it in
/// the same link
#[derive(Clone, Copy)] #[repr(C)] struct Class { c: f64, next: u32, j: u8, ty: u8 }
/// a link as the network of resistors needs it: the places of its nets and its transistors cl..cl+n
#[derive(Clone, Copy)] #[repr(C)] struct Wire { a: u16, b: u16, cl: u32, n: u32 }

/// an island of up to 64 nets.  Every net has a place (nd = the net at a place).  v = the values, t = where the nets are going, own = all nets, g = those with
/// gates, q = those in groups of pairs (see goes()).  The links that conduct: first half of kl = to the next net, second half = side links by their leaf, kd =
/// to 0 and to 1.  tk = for every input the bits of kl and kd that turn over with it, sa = the inputs at the last look, l0, d0 = kl, kd when all inputs are 0.
/// ml..mle = links of several transistors, st..ste = stars, so..soe = side links that stand alone; t0 = the place of its block in T
#[derive(Clone, Copy)] #[repr(C)] struct Net {
    v: u64, t: u64, kl: v128, kd: v128, sa: u64, g: u64, own: u64, q: u64, tk: *mut v128, ml: *mut Multi, mle: *mut Multi, st: *mut Star, ste: *mut Star, so: *mut Star, soe: *mut Star,
    nml: u32, nst: u32, nso: u32, t0: u32, nd: *mut u16, wi: *mut Wire, cl: *mut Class, nw: u32, l0: v128, d0: v128,
}
/// a link of several transistors: it conducts if one of the inputs m conducts (first half: at 1, second half: at 0); el, ed = its bit in kl and in kd
#[derive(Clone, Copy)] #[repr(C)] struct Multi { m: v128, el: v128, ed: v128 }
/// a star: net c and its leaves l; or (with m, as above) two nets c joined by a link of several transistors
#[derive(Clone, Copy)] #[repr(C)] struct Star { l: u64, c: u64, m: v128 }

/// an island of up to 512 nets: z registers of 128 places, four lanes of 32 in each, a chain stays inside its lane.  The links are kept in planes of four
/// registers: 0 = to the next net, 1, 2 = to 0 and to 1, 3.. = side links by their leaf; pl = links of one transistor (they turn over with their input: tg, be),
/// pm = links of several transistors (put together from the inputs that conduct: dl for plane 0, og, be for the others; all = all of them, used = the registers in
/// use), p0 = pl when all inputs are 0.  mn, mp = inputs of pm, tm = inputs of pl, sx = inputs of side links.  vs, gs = stars inside the lanes and across them
/// (nvs, ngs of them), ev, es, eg = those that conduct now (see wide_sides()), ready = they are up to date.  tb = the island is an input of itself
#[derive(Clone, Copy)] #[repr(C)] struct Wide {
    bus: *mut Bus, v: [v128; 4], t: [v128; 4], g: [v128; 4], own: [v128; 4], pl: [v128; 24], pm: [v128; 24], p0: [v128; 24], all: [v128; 24], sa: [u64; 2], mn: [u64; 2], mp: [u64; 2],
    tg: *mut u32, og: *mut u32, dl: *mut v128, be: *mut Bits, vs: *mut Star4, nvs: u32, gs: *mut Star4, ngs: u32, sx: [u64; 2], tm: [u64; 2], ready: bool, ev: *mut v128, nv: [u32; 4],
    es: *mut v128, ns: u32, eg: *mut u32, ng: u32, nd: *mut u16, wi: *mut Wire, cl: *mut Class, nw: u32, tb: bool, deep: bool, z: u32, used: u32,
}
/// bits m in word w of the planes
#[derive(Clone, Copy)] #[repr(C)] struct Bits { m: u64, w: u32 }
/// stars of a wide island, their leaves l in plane p: inside the lanes every lane has a star c of its own, across the lanes it is one star with its net at place at
#[derive(Clone, Copy)] #[repr(C)] struct Star4 { l: [v128; 4], c: [v128; 4], p: u32, at: u32 }

/// a bus: all nets with gates of one wide island (k), all with the same delay, each of them an input of the same other wide island (to), with the same place in both
/// strings.  Whatever changes in them at one look travels as one change, a bundle.  more = those that go to other places as well: nx nets x, the highest number
/// first, above = the nets with higher numbers.  tog = how often they have changed, bit by bit in planes, brought into the nets after n bundles at most; cares =
/// can a change to 0 (to 1) open a transistor in the other island?
#[derive(Clone, Copy)] #[repr(C)] struct Bus { tog: [v128; 8], above: [v128; 128], more: v128, x: [u16; 128], nx: u32, k: u16, to: u16, on: bool, n: u8, cares: [bool; 2] }
/// a bundle on its way: the nets m of a bus.  In the lists of moments it stands with the net number BU0 + its own number
#[derive(Clone, Copy)] #[repr(C)] struct Bundle { m: v128, bus: *mut Bus }
/// a fight that has been worked out: island k (+ 1), inputs s, nets c -> r = the ones that go to 1
#[derive(Clone, Copy)] #[repr(C)] struct Fought { s: u64, c: u64, r: u64, k: u64 }

const WHEEL: usize = 1024; const NO: u32 = u32::MAX; const NIL: u16 = u16::MAX; const SUP: u32 = 0xfffe; const BUNDLES: usize = 16; const GROUPS: usize = 600;
// how an island works: a table, an inverter, one word, several words, or every time the whole way through
const SMALL: u8 = 0; const INV: u8 = 1; const NET: u8 = 2; const WIDE: u8 = 3; const SLOW: u8 = 4;
// small islands: bits of a question at most; marks in the table: this answer is known, it was a fight.  PAIRS = an input that joins more pairs of nets than this gets a group
const TABLE: u32 = 12; const KNOWN: u32 = 0x8000; const FIGHT: u32 = 0x4000; const PAIRS: u32 = 8;
// marks in p of an island that must be looked at after every change of an input: something fights there; nothing is taken for granted there.  DUM = a place in a string that belongs to nobody
const HOTF: u32 = 1 << 30; const ODD: u32 = 1 << 31; const DUM: u8 = 63;
// flags of a net: it is on its way; it has gates; its value lives in vw only; it belongs to groups of pairs; output of an inverter that does not work as one now; somebody forced it
const PEND: u8 = 1; const GATED: u8 = 2; const STRIP: u8 = 4; const MEMBER: u8 = 16; const BROKEN: u8 = 32; const ODDN: u8 = 64;

// transistors, nets, islands; TX = the place of a net in T, LEV = 0 for nets that belong to an island, 1 + the level for those that are driven, DRV = the level it is driven to or -1, DV = the last level
// a forced net was given, POS = the place of a net in its island, BPOS = its place in a bus, LIX = its number among the nets of its island, RAIL = a supply with gates
st!(TRS: Tr, CUT: u8, ND: Node, IS: Isl, CO: Cold, CAP: f32, VAL: u8, TOG: u32, TX: u32, LEV: u8, DRV: i8, DV: u8, POS: u32, BPOS: u32, LIX: u16, RAIL: u8);
// the parts of the islands, see Cold; TA, TB = the ends of its transistors as compute() wants them
st!(LND: u32, LTR: u32, LIN: u32, INB: u8, GS: u32, TA: u16, TB: u16);
// groups of pairs, see goes(): pairs GPA, GPB [GP0[q]..GP0[q+1]], GC = how many of them go to different levels, GM = the groups of every net
st!(GP0: u32, GPA: u16, GPB: u16, GC: u32, GM0: u32, GM: u32);
// CQ = the islands that wait for a look, HOT = those of them that have a change of their own due at this very moment, FI = fights that have been worked out
st!(CQ: u16, HOT: u16, FI: Fought);
// for compute() and for building
st!(W_ST: u32, W_GR: u32, W_IX: u32, W_CS: u32, W_CE: u32, W_ON: u32, W_SEEN: u8, W_V: f64, AMAT: f64, SB: u64, AB: u64, PA: u32, LK: Link, CL: Class, W4: u32);
static mut N: usize = 0; static mut NT: usize = 0; static mut NI: usize = 0; static mut BUILT: bool = false; static mut NC: usize = 0; static mut NHOT: usize = 0; static mut NL: usize = 0;
static mut NCL: usize = 0;
static mut ASKED: f64 = 0.0; static mut DONE: f64 = 0.0; static mut QUIET: bool = false; static mut AMAX: usize = 0; static mut CUTS: u32 = 0; static mut VB: u32 = 0;
static mut NG: usize = 0; static mut TEND: u32 = 0;
// moments and ranks: SEQ = the next free rank, STEP = how many ranks a change takes (one for every island), BSTART = SEQ at the last look, RACE = ranks for looks in the middle of a moment, SWEPT = when stale ranks were cleared
static mut NOW: u32 = 0; static mut HEADS: [u16; WHEEL] = [NIL; WHEEL]; static mut BM: [u64; 16] = [0; 16];
static mut SEQ: u32 = 1; static mut STEP: u32 = 1; static mut BSTART: u32 = 1; static mut RACE: u32 = 0; static mut SWEPT: u32 = 1; static mut STEP12: usize = 12; static mut DUMMY: u64 = 0;
static mut BU0: u32 = 0; static mut NBUS: usize = 0; static mut BUNDLE: [Bundle; BUNDLES] = [Bundle { m: u64x2(0, 0), bus: core::ptr::null_mut() }; BUNDLES];
static mut BUSES: [Bus; 4] = [Bus { tog: [u64x2(0, 0); 8], above: [u64x2(0, 0); 128], more: u64x2(0, 0), x: [0; 128], nx: 0, k: 0, to: 0, on: false, n: 0, cares: [false; 2] }; 4];
static mut AMX: [f64; 4096] = [0.0; 4096]; static mut AMZ: [u64; 64] = [0; 64]; static mut AMR: [f64; 64] = [0.0; 64];

#[no_mangle]
pub unsafe extern "C" fn init(n: usize, nt: usize, ty: *const u8, ga: *const u32, a: *const u32, b: *const u32, c: *const f32, cap: *const f32, dly: *const u32) {
    N = n; NT = nt; TRS = arr(nt); CUT = arr(nt); ND = arr(n + GROUPS + 40 + BUNDLES); CAP = arr(n); VAL = arr(n); TOG = arr(n); LEV = arr(n + GROUPS + 8); DV = arr(n); DRV = arr(n);
    for i in 0..n { let x = &mut *ND.add(i); g!(DRV, i) = -1; x.isl = NIL; x.next = NIL; x.dly = (*dly.add(i)).clamp(1, WHEEL as u32 - 1) as u16; g!(CAP, i) = *cap.add(i); v!(i) = 1; }
    for i in 0..nt { g!(TRS, i) = Tr { g: *ga.add(i), a: *a.add(i), b: *b.add(i), c: *c.add(i), ty: *ty.add(i) as u32 }; (*ND.add(*ga.add(i) as usize)).fl = GATED; }
}
/// the ROM cells: pairs of neighbouring strips with the mask of the word lines that have a p transistor between them
#[no_mangle]
pub unsafe extern "C" fn rom(np: usize, a: *const u32, b: *const u32, lo: *const u32, hi: *const u32, wl: *const i32, c: f32) {
    let mask = |i: usize| *lo.add(i) as u64 | (*hi.add(i) as u64) << 32; let mut n = NT; for i in 0..np { n += mask(i).count_ones() as usize; }
    let (t, u): (*mut Tr, *mut u8) = (arr(n), arr(n)); core::ptr::copy_nonoverlapping(TRS, t, NT); core::ptr::copy_nonoverlapping(CUT, u, NT); TRS = t; CUT = u; n = NT;
    for i in 0..np { for j in 0..64 { if mask(i) >> j & 1 == 1 { g!(TRS, n) = Tr { g: *wl.add(j) as u32, a: *a.add(i), b: *b.add(i), c, ty: 0 }; n += 1; } } } NT = n;
    for j in 0..64 { if *wl.add(j) >= 0 { (*ND.add(*wl.add(j) as usize)).fl = GATED; } }
}
/// once the limit of the tables; there is nothing left to limit
#[no_mangle] pub unsafe extern "C" fn max_bits(_b: u32) {}
#[inline(always)] unsafe fn val(n: u32) -> u32 { (v!(n) >> 8) as u32 }
#[inline(always)] unsafe fn value(n: u32) -> u8 { let x = &*ND.add(n as usize); if x.fl & STRIP == 0 { val(n) as u8 } else { (*x.vw >> x.vb & 1) as u8 } }
#[inline(always)] unsafe fn bit(p: *const u64, x: u32) -> u32 { (g!(p, x >> 6) >> (x & 63) & 1) as u32 }
#[inline(always)] unsafe fn flip(p: *mut u64, x: u32) { g!(p, x >> 6) ^= 1 << (x & 63); }
unsafe fn find(p: *mut u32, mut a: u32) -> u32 { while g!(p, a) != a { g!(p, a) = g!(p, g!(p, a)); a = g!(p, a); } a }
/// does the net belong to an island (or is it driven)?
#[inline(always)] unsafe fn own(n: u32) -> bool { g!(LEV, n) == 0 }

// ------------------------------------------------------------------------------------------------ the list of moments
/// the net will change after its delay.  The nets of one moment stand in the order in which their changes happen: the highest rank first, nets of the same look by their numbers, the highest first
#[inline(always)] unsafe fn link(n: u32, key: u32) {
    let nd = ND; let x = &mut *nd.add(n as usize); let at = NOW.wrapping_add(x.dly as u32) as usize & (WHEEL - 1); x.slot = at as u16; x.key = key; x.fl |= PEND; let h = HEADS[at];
    if h != NIL && key.wrapping_sub((*nd.add(h as usize)).key) as i32 <= 0 { return link_in(n, key, h); } x.next = h; HEADS[at] = n as u16; BM[at >> 6] |= 1 << (at & 63);
}
#[inline(never)] unsafe fn link_in(n: u32, key: u32, h: u16) {
    let nd = ND; let x = &mut *nd.add(n as usize); let before = |h: u16| { let d = (*nd.add(h as usize)).key.wrapping_sub(key) as i32; d < 0 || d == 0 && (h as u32) < n };
    if before(h) { x.next = h; HEADS[x.slot as usize & (WHEEL - 1)] = n as u16; return; } let mut y = h;
    loop { let z = (*nd.add(y as usize)).next; if z == NIL || before(z) { x.next = z; (*nd.add(y as usize)).next = n as u16; return; } y = z; }
}
/// the net stays as it is after all
#[inline(never)] unsafe fn unlink(n: u32) {
    let nd = ND; let x = &mut *nd.add(n as usize); let at = x.slot as usize & (WHEEL - 1); x.fl &= !PEND; let mut y = HEADS[at];
    if y == n as u16 { HEADS[at] = x.next; if x.next == NIL { BM[at >> 6] &= !(1 << (at & 63)); } return; }
    loop { let z = &mut *nd.add(y as usize); if z.next == n as u16 { z.next = x.next; return; } y = z.next; }
}
/// a net with gates is going the other way now
#[inline(always)] unsafe fn turn(n: u32, key: u32) { t!(n) ^= 1; if (*ND.add(n as usize)).fl & PEND != 0 { unlink(n); } else { link(n, key); } }

// ------------------------------------------------------------------------------------------------ islands
/// the string of an island as compute() wants it: all inputs, then all nets of its own
unsafe fn gather(k: usize, s: *mut u64) {
    let c = &*CO.add(k); core::ptr::write_bytes(s, 0, c.kw as usize); for j in 0..c.ni { if value(g!(LIN, c.in0 + j)) != 0 { flip(s, j); } }
    for j in 0..c.nn { if value(g!(LND, c.nd0 + j)) != 0 { flip(s, c.ni + j); } }
}
/// something has been done to the island from outside: it must be looked at
unsafe fn touch(k: usize) {
    let i = &mut *IS.add(k); if (i.first.wrapping_sub(BSTART) as i32) < 0 { i.first = SEQ.wrapping_add(k as u32); } SEQ = SEQ.wrapping_add(STEP);
    if i.care == 0 { i.care = 1; g!(CQ, NC) = k as u16; NC += 1; }
}
/// brings an island into the way of working of its kind; the values of its nets are taken from VV, where they are going from T.  Afterwards the values of nets without gates
/// live only in the island (STRIP): nobody else asks for them
unsafe fn load(k: usize) {
    let (i, c) = (&mut *IS.add(k), &*CO.add(k)); i.kind = if c.odd || c.cuts != 0 && c.kind == INV { SLOW } else { c.kind }; i.tab = c.tab; i.s = [0; 2]; i.p = 0; let mut b = 0;
    for j in 0..c.ni { let y = g!(INB, c.in0 + j) as usize; if y < 128 { i.s[y >> 6] |= (val(g!(LIN, c.in0 + j)) as u64) << (y & 63); b += 1; } }
    if i.kind == NET { let m = &mut *(i.tab as *mut Net); m.v = 0; m.t = 0; m.sa = 0; m.kl = m.l0; m.kd = m.d0; }
    if i.kind == WIDE {
        let m = &mut *(i.tab as *mut Wide); m.v = [u64x2(0, 0); 4]; m.t = m.v; m.pl = m.p0; m.sa = [0; 2]; m.ready = false;
        match m.z { 1 => wide_multi::<1>(m), 2 => wide_multi::<2>(m), 3 => wide_multi::<3>(m), _ => wide_multi::<4>(m) }
    }
    for j in 0..c.nn {
        let n = g!(LND, c.nd0 + j); let x = &mut *ND.add(n as usize); x.fl &= !(STRIP | BROKEN); x.pm = 1; let (v, t) = (val(n), tn!(n) as u32);
        if i.kind == SMALL { x.vb = (b as u32 + j) as u8; x.vw = &mut i.s[0]; x.pm = 1 << x.vb; i.s[0] |= (v as u64) << x.vb; if v != t { i.p |= 1 << x.vb; } continue; }
        i.p += (v != t) as u32; x.vw = &mut DUMMY; x.vb = 0; if i.kind == SLOW { if c.kind == INV { x.fl |= BROKEN; } continue; } if i.kind == INV { continue; } let p = g!(POS, n);
        let (vw, tw) = if i.kind == NET {
            let m = i.tab as *mut Net; (&mut (*m).v as *mut u64, &mut (*m).t as *mut u64)
        } else {
            let m = i.tab as *mut Wide; ((*m).v.as_mut_ptr() as *mut u64, (*m).t.as_mut_ptr() as *mut u64)
        };
        x.vw = vw.add(p as usize >> 6); x.vb = (p & 63) as u8; *x.vw |= (v as u64) << x.vb; *tw.add(p as usize >> 6) |= (t as u64) << x.vb; if x.fl & GATED == 0 { x.fl |= STRIP; }
    }
    if i.kind == SLOW { i.p |= ODD; }
}
/// the values of all its nets go back into VV, where they are going into T
unsafe fn unload(k: usize) {
    let c = &*CO.add(k); for j in 0..c.ni { let x = g!(LIN, c.in0 + j); v!(x) = 1 << (8 * value(x)); }
    if (*IS.add(k)).kind == WIDE {
        let m = &*(c.tab as *const Wide);
        for j in 0..c.nn { let n = g!(LND, c.nd0 + j); let p = g!(POS, n); t!(n) = (*(m.t.as_ptr() as *const u32).add(p as usize >> 5) >> (p & 31) & 1) as u8; }
    }
    for j in 0..c.nn { let n = g!(LND, c.nd0 + j); let v = value(n); v!(n) = 1 << (8 * v); }
}
/// new values everywhere (in VV): nothing is on its way, every island is to be looked at
#[inline(never)] unsafe fn load_state() {
    HEADS = [NIL; WHEEL]; BM = [0; 16]; NHOT = 0;
    for n in 0..N as u32 {
        let x = &mut *ND.add(n as usize); x.fl &= !(PEND | ODDN); let v = val(n) as u8; g!(DV, n) = v;
        if g!(LEV, n) == 0 { tn!(n) = v; } else if x.fl & GATED != 0 { t!(n) = v; g!(LEV, n) = 1 + v; }
    }
    for q in 0..NG { let mut c = 0; for e in g!(GP0, q)..g!(GP0, q + 1) { c += (tn!(g!(GPA, e)) != tn!(g!(GPB, e))) as u32; } g!(GC, q) = c; t!(VB as usize + q) = (c != 0) as u8; }
    for q in 0..BUNDLES { (*BUNDLE.as_mut_ptr().add(q)).bus = core::ptr::null_mut(); } for z in 0..NBUS { bus_count(&mut *BUSES.as_mut_ptr().add(z)); }
    for k in 0..NI { (*CO.add(k)).odd = false; load(k); } for z in 0..NBUS { bus_on(&mut *BUSES.as_mut_ptr().add(z)); }
    for k in 0..NI {
        let i = &mut *IS.add(k); if (i.first.wrapping_sub(BSTART) as i32) < 0 { i.first = SEQ.wrapping_add(k as u32); } if i.care == 0 { i.care = 1; g!(CQ, NC) = k as u16; NC += 1; }
    }
    SEQ = SEQ.wrapping_add(STEP);
}
/// the pairs of ends that input j of island k joins when it goes to ty, every pair once
unsafe fn pairs(k: usize, j: u32, ty: u32, p: *mut u32) -> u32 {
    let c = &*CO.add(k); let gs = GS.add(c.gs0 as usize); let mut n = 0;
    for e in g!(gs, 2 * j + ty)..g!(gs, 2 * j + ty + 1) {
        let t = g!(TRS, g!(LTR, c.tr0 + e)); if t.a == t.b { continue; } let v = t.a.min(t.b) | t.a.max(t.b) << 16; let mut q = 0; while q < n && g!(p, q) != v { q += 1; }
        if q == n { g!(p, n) = v; n += 1; }
    }
    n
}
/// what every wire does to the islands it goes to, for both directions.  First run: counts, second run: writes.  Inputs that are also ends of transistors, and those of islands that are
/// always walked through, join the two nets that never agree (c0 always 0, c0 + 1 always 1): every change of them leads to a look
unsafe fn uses(fill: bool) {
    let c0 = N as u32; NG = 0; let mut np = 0; let two = |a: u32| (a & 0xffff) as u16; let tx = |a: u32| { let a = a & 0xffff; if a < c0 { g!(TX, a) as u16 } else { a as u16 } };
    let cnt = |x: u32, v: usize, w: usize| W4.add(6 * x as usize + 3 * v + w);
    for k in 0..NI {
        let c = &*CO.add(k); let mem = remembers(k);
        // w: 0 inverters, 1 the usual ones, 2 those of the second word of a wide island
        let put = |x: u32, v: usize, w: usize, e: u32, b: u32, more: u8| {
            let q = cnt(x, v, w);
            if fill {
                let h = &*(*ND.add(x as usize)).us[v]; *(if w == 2 { h.e } else { h.u }).add(*q as usize) = Use { i: IS.add(k), x: tx(e), y: tx(e >> 16), k: k as u16, b: b as u8, more };
            } *q += 1;
        };
        for j in 0..c.ni {
            let x = g!(LIN, c.in0 + j); if g!(RAIL, x) != 0 { for v in 0..2 { put(x, v, 1, c0 + 2 | c0 << 16, DUM as u32, 2); } continue; } let b = g!(INB, c.in0 + j) as u32;
            if c.kind == INV {
                for v in 0..2 { let q = cnt(x, v, 0); if fill { *((*ND.add(x as usize)).us[v].add(1) as *mut u16).add(*q as usize) = g!(LND, c.nd0) as u16; } *q += 1; } continue;
            }
            if c.kind == SLOW { for v in 0..2 { put(x, v, 1, c0 + 1 | c0 << 16, DUM as u32, 0); } continue; }
            let end = !own(x) && { let mut z = false; for e in 0..c.ntr { z |= g!(TA, c.tr0 + e) as u32 == 0x8000 | j || g!(TB, c.tr0 + e) as u32 == 0x8000 | j; } z };
            for v in 0..2u32 {
                let p = PA; let mut n = pairs(k, j, v, p);
                if end || c.kind != SMALL && n > PAIRS || c.kind == WIDE && !mem && n != 0 {
                    if !end && mem && NG < GROUPS {
                        if fill { g!(GP0, NG) = np; for e in 0..n { g!(GPA, np + e) = two(g!(p, e)); g!(GPB, np + e) = two(g!(p, e) >> 16); } g!(GP0, NG + 1) = np + n; } np += n;
                        g!(p, 0) = VB + NG as u32 | c0 << 16; NG += 1;
                    } else { g!(p, 0) = c0 + 1 | c0 << 16; } n = 1;
                }
                if n == 0 { g!(p, 0) = c0 * 65537; n = 1; } let far = c.kind == WIDE && (b > 63 || n > 1);
                for q in 0..n { let last = q + 1 == n; put(x, v as usize, 1 + far as usize, g!(p, q), if last { b } else { DUM as u32 + 64 * far as u32 }, !last as u8); }
            }
        }
    }
    if !fill { GP0 = arr(NG + 1); GPA = arr(np as usize); GPB = arr(np as usize); GC = arr(NG); }
}
/// cuts the chip into islands; called once, after all supplies and inputs have been driven
#[cold] #[inline(never)]
unsafe fn build() {
    let (n, total) = (N, NT); if n > 64000 { w::unreachable() } let p: *mut u32 = arr(n); for i in 0..n { g!(p, i) = i as u32; } let free = |x: u32| g!(DRV, x) < 0;
    let hasg = |x: u32| (*ND.add(x as usize)).fl & GATED != 0;
    for i in 0..total { let t = g!(TRS, i); if free(t.a) && free(t.b) { let (x, y) = (find(p, t.a), find(p, t.b)); g!(p, x) = y; } }
    let (own_, cnt, used, num): (*mut u32, *mut u32, *mut u8, *mut u32) = (arr(total), arr(n), arr(n), arr(n)); LIX = arr(n); let bt = LIX;
    for i in 0..total {
        let t = g!(TRS, i); let o = if free(t.a) { find(p, t.a) } else if free(t.b) { find(p, t.b) } else { NO }; g!(own_, i) = o;
        if o != NO { g!(used, t.a) = 1; g!(used, t.b) = 1; g!(cnt, o) += 1; }
    }
    NI = 0; for i in 0..n as u32 { g!(num, i) = NO; if free(i) && g!(used, i) != 0 && find(p, i) == i && g!(cnt, i) != 0 { g!(num, i) = NI as u32; NI += 1; } }
    if NI > 65000 { w::unreachable() } STEP = NI as u32 + 1; IS = arr(NI + 1); CO = arr(NI + 1); LND = arr(n); LTR = arr(total); TA = arr(total); TB = arr(total); CQ = arr(NI + 1);
    HOT = arr(NI + 1); GS = arr(4 * total + 2 * NI); LIN = arr(2 * total); INB = arr(2 * total); let lin = LIN;
    for i in 0..n as u32 { if free(i) && g!(used, i) != 0 { let k = g!(num, find(p, i)); (*ND.add(i as usize)).isl = k as u16; (*CO.add(k as usize)).nn += 1; } } let mut q = 0;
    for k in 0..NI { let i = &mut *CO.add(k); i.nd0 = q; q += i.nn; i.nn = 0; }
    for x in 0..n as u32 { let nd = &mut *ND.add(x as usize); if nd.isl != NIL { let i = &mut *CO.add(nd.isl as usize); g!(bt, x) = i.nn as u16; g!(LND, i.nd0 + i.nn) = x; i.nn += 1; } }
    for i in 0..total { if g!(own_, i) != NO { (*CO.add(g!(num, g!(own_, i)) as usize)).ntr += 1; } } q = 0; for k in 0..NI { let i = &mut *CO.add(k); i.tr0 = q; q += i.ntr; i.ntr = 0; }
    for x in 0..total { if g!(own_, x) != NO { let i = &mut *CO.add(g!(num, g!(own_, x)) as usize); g!(LTR, i.tr0 + i.ntr) = x as u32; i.ntr += 1; } }
    // which driven nets are ends of transistors: constants (nobody's gate), rails (ends in very many islands: they are not a part of the question, if one ever moves its islands go the slow way), others
    RAIL = arr(n); let ends: *mut u32 = arr(n); let lk: *mut u32 = arr(n); let (mark, mb): (*mut u32, *mut u32) = (arr(n), arr(n)); for i in 0..n { g!(mark, i) = NO; g!(lk, i) = NO; }
    let (mut at, mut ng, mut mt, mut mn, mut mw) = (0u32, 0u32, 0u32, 0u32, 1u32); let (key, ord): (*mut u32, *mut u32) = (arr(total), arr(total));
    for k in 0..NI {
        let c = &mut *CO.add(k); c.in0 = at; let mut ni = 0;
        let inp = |x: u32, ni: &mut u32| -> u32 { if g!(mark, x) != k as u32 { g!(mark, x) = k as u32; g!(mb, x) = *ni; g!(lin, at + *ni) = x; *ni += 1; } g!(mb, x) };
        for j in 0..c.ntr {
            let t = g!(TRS, g!(LTR, c.tr0 + j)); g!(key, j) = inp(t.g, &mut ni) << 1 | t.ty;
            for x in [t.a, t.b] { if !free(x) { if hasg(x) { inp(x, &mut ni); } if g!(lk, x) != k as u32 { g!(lk, x) = k as u32; g!(ends, x) += 1; } } }
        }
        // the transistors in the order of their gates (a counting sort), so that a look walks through the conducting ones only
        let gs = GS.add(ng as usize); c.gs0 = ng; for j in 0..c.ntr { g!(gs, g!(key, j) + 1) += 1; } for j in 0..2 * ni { g!(gs, j + 1) += g!(gs, j); }
        for j in 0..c.ntr { g!(ord, g!(gs, g!(key, j))) = g!(LTR, c.tr0 + j); g!(gs, g!(key, j)) += 1; } for j in (0..2 * ni).rev() { g!(gs, j + 1) = g!(gs, j); } g!(gs, 0) = 0;
        ng += 2 * ni + 2;
        for j in 0..c.ntr {
            let t = g!(TRS, g!(ord, j)); g!(LTR, c.tr0 + j) = g!(ord, j);
            for e in 0..2 {
                let x = if e == 0 { t.a } else { t.b };
                let v = if free(x) { g!(bt, x) as u32 } else if !hasg(x) { if g!(DRV, x) != 0 { 0xffff } else { 0xfffe } } else { 0x8000 | inp(x, &mut ni) };
                if e == 0 { g!(TA, c.tr0 + j) = v as u16 } else { g!(TB, c.tr0 + j) = v as u16 }
            }
        }
        at += ni; c.ni = ni; c.kw = (ni + c.nn + 63) / 64; mt = mt.max(c.ntr); mn = mn.max(c.nn); mw = mw.max(c.kw);
    }
    W_ST = arr(mn as usize); W_GR = arr(mn as usize); W_IX = arr(mn as usize); W_CS = arr(mn as usize + 1); W_CE = arr(2 * mt as usize); W_ON = arr(mt as usize); W_SEEN = arr(mn as usize);
    W_V = arr(mn as usize); SB = arr(mw as usize); AB = arr(mw as usize); PA = arr(mt as usize + 16); W4 = arr(6 * n + 4000); LK = arr(mt as usize); CL = arr(mt as usize); POS = arr(n);
    BPOS = arr(n); TX = arr(n); for x in 0..n { g!(TX, x) = x as u32; } TEND = (n + GROUPS + 40 + BUNDLES) as u32 + 63 & !63; FI = arr(1024);
    for x in 0..n as u32 { if !free(x) { let v = val(x) as u8; g!(LEV, x) = 1 + v; t!(x) = v; if hasg(x) && g!(ends, x) >= 64 { g!(RAIL, x) = 1; } } }
    // three nets that do not exist: always 0, always 1, a rail that moves
    let c0 = n; for z in 0..GROUPS + 3 { g!(LEV, c0 + z) = 1; } t!(c0 + 1) = 1; t!(c0 + 2) = 1; VB = n as u32 + 3; BU0 = (n + GROUPS + 40) as u32;
    for k in 0..NI {
        let c = &*CO.add(k); let mut b = 0u32; for j in 0..c.ni { let r = g!(RAIL, g!(LIN, c.in0 + j)) != 0; g!(INB, c.in0 + j) = if r { 255 } else { b.min(250) as u8 }; b += !r as u32; }
    }
    for k in 0..NI { kinds(k); } for k in 0..NI { find_bus(k); }
    // the uses: counted, then written down
    core::ptr::write_bytes(W4, 0, 6 * n); uses(false); let size = |q: usize| 16 + (g!(W4, q) as usize * 2 + 3 & !3) + (g!(W4, q + 1) + g!(W4, q + 2)) as usize * 12; let mut z = 0;
    for q in 0..2 * n { z += size(3 * q); } let mut u = alloc(z);
    for x in 0..n {
        for v in 0..2 {
            let q = 6 * x + 3 * v; let l = u as *mut List; let a = u.add(16 + (g!(W4, q) as usize * 2 + 3 & !3)) as *mut Use; let e = a.add(g!(W4, q + 1) as usize);
            *l = List { u: a, e, f: e.add(g!(W4, q + 2) as usize), nv: g!(W4, q) }; (*ND.add(x)).us[v] = l; u = u.add(size(q));
        }
    }
    core::ptr::write_bytes(W4, 0, 6 * n); uses(true);
    // which nets belong to which groups of pairs
    let fill: *mut u32 = arr(n + 1); GM0 = arr(n + 1); for e in 0..g!(GP0, NG) { for x in [g!(GPA, e), g!(GPB, e)] { g!(GM0, x + 1) += 1; } }
    for x in 0..n { g!(GM0, x + 1) += g!(GM0, x); g!(fill, x) = g!(GM0, x); } GM = arr(g!(GM0, n) as usize);
    for q in 0..NG {
        for e in g!(GP0, q)..g!(GP0, q + 1) {
            let (a, b) = (g!(GPA, e), g!(GPB, e));
            for (x, y) in [(a, b), (b, a)] { let f = g!(fill, x); g!(fill, x) += 1; g!(GM, f) = q as u32 | g!(TX, y) << 16; if own(x as u32) { (*ND.add(x as usize)).fl |= MEMBER; } }
        }
    }
    for k in 0..NI { members(k); } BUILT = true; load_state();
}
/// notes in a one-word island which of its nets belong to groups of pairs
unsafe fn members(k: usize) {
    let c = &*CO.add(k);
    if c.kind == NET { let m = &mut *(c.tab as *mut Net); for j in 0..c.nn { let n = g!(LND, c.nd0 + j); if (*ND.add(n as usize)).fl & MEMBER != 0 { m.q |= 1 << g!(POS, n); } } }
}
/// which way of working fits the island?
unsafe fn kinds(k: usize) {
    let c = &mut *CO.add(k); let mut b = 0; let mut inv = c.nn == 1; let gs = GS.add(c.gs0 as usize); let out = g!(LND, c.nd0); let mut end = false; let mut odd = false;
    for j in 0..c.nn { odd |= !(g!(CAP, g!(LND, c.nd0 + j)) > 0.0); }
    for j in 0..c.ni {
        let x = g!(LIN, c.in0 + j); let rail = g!(RAIL, x) != 0; if !rail { b += 1; }
        for e in g!(gs, 2 * j)..g!(gs, 2 * j + 2) {
            let t = g!(TRS, g!(LTR, c.tr0 + e)); let o = if t.a == out { t.b } else { t.a }; inv &= !rail && x != out && t.a != t.b && !own(o) && g!(LEV, o) as u32 == 2 - t.ty;
        }
        if !rail { inv &= g!(gs, 2 * j) != g!(gs, 2 * j + 1) && g!(gs, 2 * j + 1) != g!(gs, 2 * j + 2); }
    }
    for z in 0..c.ntr {
        if g!(CUT, g!(LTR, c.tr0 + z)) != 0 { c.cuts += 1; }
        for o in [g!(TA, c.tr0 + z) as u32, g!(TB, c.tr0 + z) as u32] { if o >= 0x8000 && o < 0xfffe { end |= g!(RAIL, g!(LIN, c.in0 + (o & 0x7fff))) == 0; } }
    }
    c.kind = SLOW; c.tab = core::ptr::null_mut(); if odd { return; }
    if inv && b == 1 && !end && (*ND.add(out as usize)).fl & GATED != 0 { c.kind = INV; return; }
    if b + c.nn <= TABLE {
        c.kind = SMALL; c.tab = arr(16 + (1usize << (b + c.nn))); let h = c.tab; g!(h, 1) = b as u16;
        for j in 0..c.nn { let n = g!(LND, c.nd0 + j); g!(h, 2 + b + j) = n as u16; if (*ND.add(n as usize)).fl & GATED != 0 { g!(h, 0) |= 1 << (b + j); } } return;
    }
    if end || b > 126 { return; } if b <= 63 && c.nn <= 64 && build_net(k) { (*CO.add(k)).kind = NET; } else if build_wide(k) { (*CO.add(k)).kind = WIDE; }
}
/// the links of an island (LK) and its transistors one by one (CL; all of one gate and type between the same nets as one), with whatever is broken in them now
unsafe fn links(k: usize) {
    let c = &*CO.add(k); let gs = GS.add(c.gs0 as usize); NL = 0; NCL = 0; let first = W_ST; for j in 0..c.nn { g!(first, j) = NO; }
    for j in 0..c.ni {
        let x = g!(LIN, c.in0 + j); let rail = g!(RAIL, x) != 0; let cb = g!(INB, c.in0 + j) as u32;
        for ty in 0..2u32 {
            for e in g!(gs, 2 * j + ty)..g!(gs, 2 * j + ty + 1) {
                let tr = g!(LTR, c.tr0 + e); let t = g!(TRS, tr); let cut = g!(CUT, tr); let base = !(rail && val(x) != ty); if t.a == t.b || !base && cut != 2 { continue; }
                let id = |x: u32| if own(x) { g!(LIX, x) as u32 } else { SUP + g!(LEV, x) as u32 - 1 }; let (a, b) = (id(t.a).min(id(t.b)), id(t.a).max(id(t.b))); let mut q = g!(first, a);
                while q != NO && (*LK.add(q as usize)).b != b { q = (*LK.add(q as usize)).next; }
                if q == NO {
                    q = NL as u32; NL += 1; *LK.add(q as usize) = Link { a, b, mn: [0; 2], mp: [0; 2], n: 0, nb: 0, seen: NO, next: g!(first, a), cl: NO, fix: false, used: 0 };
                    g!(first, a) = q;
                }
                let l = &mut *LK.add(q as usize); if base && l.seen != 2 * j + ty { l.seen = 2 * j + ty; l.nb += 1; } if cut == 1 { continue; } let fix = rail || cut == 2;
                let jj = if fix { 255 } else { cb as u8 }; let mut z = l.cl;
                while z != NO && !((*CL.add(z as usize)).j == jj && ((*CL.add(z as usize)).ty == ty as u8 || fix)) { z = (*CL.add(z as usize)).next; }
                if z != NO { (*CL.add(z as usize)).c += t.c as f64; continue; } *CL.add(NCL) = Class { c: t.c as f64, next: l.cl, j: jj, ty: ty as u8 }; l.cl = NCL as u32; NCL += 1;
                l.n += 1; if fix { l.fix = true; } else { let m = if ty == 1 { &mut l.mn } else { &mut l.mp }; m[cb as usize >> 6] |= 1 << (cb & 63); }
            }
        }
    }
}
/// lays the nets of an island out along chains: a link joins two ends of chains, links between nets with few links first; a chain has at most `most` nets and stays inside a lane of `lane` places
unsafe fn chains(nn: usize, most: u32, lane: u32, lanes: u32, thick: bool) -> bool {
    let q4: *mut u32 = W4; let (deg, up, dn, root, len) = (q4, q4.add(nn), q4.add(2 * nn), q4.add(3 * nn), q4.add(4 * nn)); let pos = q4.add(5 * nn);
    for q in 0..nn { g!(deg, q) = 0; g!(up, q) = NO; g!(dn, q) = NO; g!(root, q) = q as u32; g!(len, q) = 1; g!(pos, q) = NO; }
    for q in 0..NL { let l = &*LK.add(q); if l.b < SUP && l.nb != 0 { g!(deg, l.a) += 1; g!(deg, l.b) += 1; } } let ends = |x: u32| (g!(up, x) != NO) as u32 + (g!(dn, x) != NO) as u32;
    loop {
        let (mut bq, mut bd) = (usize::MAX, u32::MAX);
        for q in 0..NL {
            let l = &mut *LK.add(q); if l.nb == 0 && l.b < SUP { l.used = 2; } if l.used != 0 || l.b >= SUP { continue; }
            let d = g!(deg, l.a).max(g!(deg, l.b)) + if thick && l.nb > 1 { 0 } else { 1000 }; if d < bd { bd = d; bq = q; }
        }
        if bq == usize::MAX { break; } let l = &mut *LK.add(bq); l.used = 2; let (ra, rb) = (find(root, l.a), find(root, l.b));
        if ends(l.a) < 2 && ends(l.b) < 2 && ra != rb && g!(len, ra) + g!(len, rb) <= most {
            l.used = 1; g!(root, ra) = rb; g!(len, rb) += g!(len, ra); for (x, y) in [(l.a, l.b), (l.b, l.a)] { if g!(up, x) == NO { g!(up, x) = y; } else { g!(dn, x) = y; } }
        }
    }
    // the places: lane after lane; the first chain of a lane is the longest that is left, then come the chains with most links to what is there already
    let ties = q4.add(6 * nn); for q in 0..nn as u32 { g!(root, q) = find(root, q); }
    for ln in 0..lanes {
        let mut room = lane; let base = ln * lane; let mut at = base;
        loop {
            for q in 0..nn { g!(ties, q) = 0; }
            if lanes > 1 && at != base {
                for z in 0..NL {
                    let l = &*LK.add(z); if l.b >= SUP || l.nb == 0 { continue; } let (pa, pb) = (g!(pos, l.a), g!(pos, l.b));
                    if pb != NO { g!(ties, g!(root, l.a)) += (pb >= base) as u32; } else if pa != NO { g!(ties, g!(root, l.b)) += (pa >= base) as u32; }
                }
            }
            let (mut bq, mut bs) = (NO, 0u32);
            for q in 0..nn as u32 {
                if g!(pos, q) != NO || g!(root, q) != q || g!(len, q) > room { continue; } let score = if lanes == 1 { 1 } else { g!(len, q) + 100 * g!(ties, q) };
                if score > bs { bs = score; bq = q; }
            }
            // one lane: in the order of the numbers
            if bq == NO { break; } let mut x = bq; if lanes == 1 { x = 0; while g!(pos, x) != NO { x += 1; } } let mut from = NO;
            if ends(x) == 2 { loop { let y = if g!(up, x) != from { g!(up, x) } else { g!(dn, x) }; from = x; x = y; if ends(x) < 2 { break; } } } room -= g!(len, find(root, x)); from = NO;
            loop {
                g!(pos, x) = at; at += 1; let y = if g!(up, x) != NO && g!(up, x) != from { g!(up, x) } else if g!(dn, x) != NO && g!(dn, x) != from { g!(dn, x) } else { NO };
                if y == NO { break; } from = x; x = y;
            }
        }
    }
    for q in 0..nn { if g!(pos, q) == NO { return false; } } true
}
/// the links of the island with the places of their nets, for the networks of resistors
unsafe fn keep(nn: usize, wi: *mut Wire, cl: *mut Class) {
    let mut z = 0;
    for q in 0..NL {
        let l = &*LK.add(q); *wi.add(q) = Wire { a: place(nn, l.a) as u16, b: if l.b >= SUP { l.b as u16 } else { place(nn, l.b) as u16 }, cl: z, n: l.n };
        z += l.n; let (mut e, mut at) = (l.cl, z); while e != NO { at -= 1; let c = *CL.add(e as usize); *cl.add(at as usize) = c; e = c.next; }
    }
}
/// (after chains()) the length of the chain of net x, and the place of net x
unsafe fn chain_len(nn: usize, x: u32) -> u32 { g!(W4, 4 * nn + find(W4.add(3 * nn), x) as usize) }
unsafe fn place(nn: usize, x: u32) -> u32 { g!(W4, 5 * nn + x as usize) }
/// memory for the masks; an island that is built anew takes its old memory
unsafe fn block(c: &mut Cold, n: usize) -> *mut u8 { if c.room < n { c.block = alloc(n); c.room = n; } else { core::ptr::write_bytes(c.block, 0, n); } c.block }
struct Parts { at: usize } impl Parts { fn take(&mut self, n: usize) -> usize { let a = self.at; self.at = a + n + 63 & !63; a } }

// ---- up to 64 nets: everything in single words
/// builds the masks of an island of one word; false if it does not fit.  Of two layouts (links of several transistors go into the chains first, or not) the cheaper one is chosen when the
/// chip is cut; it stays for life, a broken transistor only changes what its link does
unsafe fn build_net(k: usize) -> bool {
    let h = (*CO.add(k)).thick; if h != 0 { return lay_net(k, h == 2) < 1000; } if TEND > 65000 { return false; } let a = lay_net(k, true); let b = lay_net(k, false);
    (*CO.add(k)).thick = 1 + (a < b) as u8; if a < b { lay_net(k, true); } if a.min(b) >= 1000 { (*CO.add(k)).thick = 0; return false; } let c = &*CO.add(k);
    (*(c.tab as *mut Net)).t0 = TEND; for j in 0..c.nn { let n = g!(LND, c.nd0 + j); g!(TX, n) = TEND + g!(POS, n); } TEND += 64; true
}
/// returns how much work a look will be
unsafe fn lay_net(k: usize, thick: bool) -> u32 {
    let c = &mut *CO.add(k); let nn = c.nn as usize; links(k); chains(nn, 16, 64, 1, thick); let mut z = Parts { at: 0 }; z.take(core::mem::size_of::<Net>());
    let (o_nd, o_tk, o_ml, o_st, o_wi, o_cl) = (z.take(128), z.take(32 * 66), z.take(48 * (NL + 2)), z.take(32 * (NL + 2)), z.take(12 * (NL + 2)), z.take(16 * (NCL + 2)));
    let p = block(c, z.at + 256); let m = &mut *(p as *mut Net); m.nd = p.add(o_nd) as *mut u16; m.tk = p.add(o_tk) as *mut v128; m.ml = p.add(o_ml) as *mut Multi;
    m.st = p.add(o_st) as *mut Star; m.wi = p.add(o_wi) as *mut Wire; m.cl = p.add(o_cl) as *mut Class; m.nw = NL as u32; keep(nn, m.wi, m.cl); let tk = m.tk as *mut u64;
    let (mut l0, mut d0) = ([0u64; 2], [0u64; 2]); let single = |l: &Link| l.fix || l.n == 1; let mut leaf = 0u64; let ps = |x: u32| 1u64 << place(nn, x);
    let put = |l: &Link, w: usize, b: u64, l0: &mut [u64; 2], d0: &mut [u64; 2]| {
        let base = if w < 2 { l0 } else { d0 }; if l.fix { base[w & 1] |= b; return; } if l.mp[0] != 0 { base[w & 1] |= b; }
        g!(tk, 4 * (l.mn[0] | l.mp[0]).trailing_zeros() as usize + w) |= b;
    };
    for q in 0..NL {
        let l = &mut *LK.add(q); let (w_, b) = if l.b >= SUP { (2 + (l.b & 1) as usize, ps(l.a)) } else if l.used == 1 { (0, ps(l.a).min(ps(l.b))) } else { continue }; l.used = 3;
        if single(l) { put(l, w_, b, &mut l0, &mut d0); } else {
            let e = |z: usize| if w_ == z { b } else { 0 }; *m.ml.add(m.nml as usize) = Multi { m: u64x2(l.mn[0], l.mp[0]), el: u64x2(e(0), 0), ed: u64x2(e(2), e(3)) }; m.nml += 1;
        }
    }
    // side links: stars around the nets with most of them; a net can be a leaf only once, what is left over (and links of several transistors) stands for itself
    loop {
        let mut leaves = [0u32; 64]; let lv = leaves.as_mut_ptr();
        for q in 0..NL { let l = &*LK.add(q); if l.used == 2 && single(l) { g!(lv, l.a) += (leaf & ps(l.b) == 0) as u32; g!(lv, l.b) += (leaf & ps(l.a) == 0) as u32; } }
        let (mut bx, mut bn) = (NO, 0); for x in 0..nn as u32 { if g!(lv, x) > bn { bn = g!(lv, x); bx = x; } }
        if bx == NO { break; } let mut s = Star { l: 0, c: ps(bx), m: u64x2(0, 0) };
        for q in 0..NL {
            let l = &mut *LK.add(q); if l.used != 2 || !single(l) || (l.a != bx && l.b != bx) { continue; } let b = ps(if l.a == bx { l.b } else { l.a }); if leaf & b != 0 { continue; }
            leaf |= b; l.used = 3; s.l |= b; put(l, 1, b, &mut l0, &mut d0);
        } *m.st.add(m.nst as usize) = s; m.nst += 1;
    }
    for q in 0..NL {
        let l = &mut *LK.add(q); if l.used != 2 { continue; } l.used = 3;
        *m.st.add((m.nst + m.nso) as usize) = Star { l: 0, c: ps(l.a) | ps(l.b), m: if l.fix { u64x2(u64::MAX, u64::MAX) } else { u64x2(l.mn[0], l.mp[0]) } }; m.nso += 1;
    }
    if m.nst + m.nso > 40 { return 1000; } m.mle = m.ml.add(m.nml as usize); m.ste = m.st.add(m.nst as usize); m.so = m.ste; m.soe = m.so.add(m.nso as usize);
    m.t0 = g!(TX, g!(LND, c.nd0)) & !63; m.l0 = u64x2(l0[0], l0[1]); m.d0 = u64x2(d0[0], d0[1]); c.tab = p as *mut u16;
    for j in 0..c.nn {
        let n = g!(LND, c.nd0 + j); let p = place(nn, j); g!(POS, n) = p; g!(m.nd, p) = n as u16; m.own |= 1 << p; if (*ND.add(n as usize)).fl & GATED != 0 { m.g |= 1 << p; }
    }
    m.nst * 2 + m.nso * 3 + m.nml
}
/// everything that hangs together with the nets r over the links l (net to next net of a chain) and e..f (side links).  Upwards: r + l, the carry runs along all links that conduct in a row and
/// turns them over; downwards: shifts by 1, 2, 4, 8 (a chain has at most 16 nets); then the stars: whoever touches one net of a star has them all.  Again until nothing is new
#[inline(always)]
unsafe fn spread64(mut r: v128, l: u64, e: *const v128, f: *const v128) -> v128 {
    let l = u64x2_splat(l); let p2 = v128_and(l, u64x2_shr(l, 1)); let p4 = v128_and(p2, u64x2_shr(p2, 2)); let p8 = v128_and(p4, u64x2_shr(p4, 4)); let zero = u64x2(0, 0);
    loop {
        r = v128_or(r, v128_xor(i64x2_add(l, v128_and(r, l)), l)); r = v128_or(r, v128_and(u64x2_shr(r, 1), l)); r = v128_or(r, v128_and(u64x2_shr(r, 2), p2));
        r = v128_or(r, v128_and(u64x2_shr(r, 4), p4)); r = v128_or(r, v128_and(u64x2_shr(r, 8), p8)); if e == f { return r; } let was = r; let mut q = e;
        loop { let x = *q; q = q.add(1); r = v128_or(r, v128_andnot(x, i64x2_eq(v128_and(r, x), zero))); if hide(q) == f { break; } } if !v128_any_true(v128_xor(r, was)) { return r; }
    }
}
/// the compiler shall not know how often a short loop runs, otherwise it unrolls it and the loop becomes slower
#[inline(always)] fn hide<T>(p: *const T) -> *const T { p }
/// where are the nets of an island going?   All links of the island as masks, then the levels of the two supplies spread along the chains and over the side links until nothing new is
/// reached, both at once in the two halves of a register.  r0, r1 = what hangs together with 0 and with 1, both = a fight, fl = hangs in the air: keeps its charge, unless nets with
/// different charges have been joined (mixed)
#[inline(never)]
unsafe fn ask_net(i: &mut Isl, k: usize, key: u32) {
    let m = &mut *(i.tab as *mut Net); let (s, v) = (i.s[0] & !(1 << DUM), m.v); #[cfg(check)] check0(k);
    // four inputs at a time, without asking whether there are so many (behind the last one stands an empty entry): most looks have two to four
    let mut d = s ^ m.sa; m.sa = s; let (mut kl, mut kd) = (m.kl, m.kd); let tk = m.tk;
    loop {
        let t = tk.add(2 * d.trailing_zeros() as usize); d &= d.wrapping_sub(1); kl = v128_xor(kl, *t); kd = v128_xor(kd, *t.add(1)); let t = tk.add(2 * d.trailing_zeros() as usize);
        d &= d.wrapping_sub(1); kl = v128_xor(kl, *t); kd = v128_xor(kd, *t.add(1)); let t = tk.add(2 * d.trailing_zeros() as usize); d &= d.wrapping_sub(1); kl = v128_xor(kl, *t);
        kd = v128_xor(kd, *t.add(1)); let t = tk.add(2 * d.trailing_zeros() as usize); d &= d.wrapping_sub(1); kl = v128_xor(kl, *t); kd = v128_xor(kd, *t.add(1)); if d == 0 { break; }
    }
    m.kl = kl; m.kd = kd;
    // all ones if none of these inputs conducts
    let sv = u64x2(s, !s); let zero = u64x2(0, 0); let open = |a: v128| { let x = v128_and(sv, a); i64x2_eq(v128_or(x, i64x2_shuffle::<1, 0>(x, x)), zero) };
    let mut q = m.ml as *const Multi; while q != m.mle { let z = open((*q).m); kl = v128_or(kl, v128_andnot((*q).el, z)); kd = v128_or(kd, v128_andnot((*q).ed, z)); q = q.add(1); }
    let mut e: [core::mem::MaybeUninit<v128>; 41] = [core::mem::MaybeUninit::uninit(); 41]; let e0 = e.as_mut_ptr() as *mut v128; let mut e = e0; let kx = i64x2_shuffle::<1, 1>(kl, kl);
    let mut q = m.st as *const Star; while q != m.ste { let y = v128_and(kx, u64x2_splat((*q).l)); *e = v128_or(y, u64x2_splat((*q).c)); e = e.add(v128_any_true(y) as usize); q = q.add(1); }
    while q != m.soe { let y = v128_andnot(u64x2_splat((*q).c), open((*q).m)); *e = y; e = e.add(v128_any_true(y) as usize); q = q.add(1); } let ls = u64x2_extract_lane::<0>(kl);
    let r = spread64(kd, ls, e0, e); let (r0, r1) = (u64x2_extract_lane::<0>(r), u64x2_extract_lane::<1>(r)); let (both, fl) = (r0 & r1, m.own & !(r0 | r1)); let mut t = r1 & !r0 | v & fl;
    let mut mixed = 0;
    if fl != 0 {
        let mut x = zero; let (vn, f) = (u64x2(v, !v), u64x2_splat(fl)); let mut q = e0 as *const v128;
        while q != e { let y = i64x2_eq(v128_and(*q, vn), zero); x = v128_or(x, v128_andnot(v128_and(*q, f), v128_or(y, i64x2_shuffle::<1, 0>(y, y)))); q = q.add(1); }
        mixed = ls & fl & (v ^ v >> 1) | u64x2_extract_lane::<0>(x);
    }
    if both | mixed != 0 { t = odd_groups(m, k, s, t, both, mixed, ls, e0, e); } let x = t ^ m.t; m.t = t; let g = m.g; let quiet = x & !g; m.v = v ^ quiet;
    i.p = ((t ^ v) & g).count_ones() | if both != 0 { HOTF } else { 0 }; let nd = m.nd;
    if x & m.q != 0 { let mut z = x & m.q; while z != 0 { let n = g!(nd, z.trailing_zeros()) as u32; z &= z - 1; goes(n, tn!(n) ^ 1); } }
    if QUIET { let mut z = quiet; while z != 0 { (*ND.add(g!(nd, z.trailing_zeros()) as usize)).tog += 1; z &= z - 1; } } write_t(m.t0, t); let mut z = x & g;
    while z != 0 { let n = g!(nd, z.trailing_zeros()) as u32; z &= z - 1; if (*ND.add(n as usize)).fl & PEND != 0 { unlink(n); } else { link(n, key); } } #[cfg(check)] check1(k);
}
/// the 64 bits of t as 64 bytes from place t0 of T on
#[inline(always)] unsafe fn write_t(t0: u32, t: u64) {
    let p = (core::ptr::addr_of_mut!(T) as *mut u8).add(t0 as usize) as *mut v128; let x = u64x2_splat(t); let b = w::u8x16(1, 2, 4, 8, 16, 32, 64, 128, 1, 2, 4, 8, 16, 32, 64, 128);
    let one = w::u8x16_splat(1); let zero = u64x2(0, 0); let f = |y: v128| v128_andnot(one, w::i8x16_eq(v128_and(y, b), zero));
    *p = f(w::i8x16_shuffle::<0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1>(x, x)); *p.add(1) = f(w::i8x16_shuffle::<2, 2, 2, 2, 2, 2, 2, 2, 3, 3, 3, 3, 3, 3, 3, 3>(x, x));
    *p.add(2) = f(w::i8x16_shuffle::<4, 4, 4, 4, 4, 4, 4, 4, 5, 5, 5, 5, 5, 5, 5, 5>(x, x)); *p.add(3) = f(w::i8x16_shuffle::<6, 6, 6, 6, 6, 6, 6, 6, 7, 7, 7, 7, 7, 7, 7, 7>(x, x));
}
/// the groups of nets between two supplies (both) and those that hang in the air with different charges (mixed)
#[inline(never)] unsafe fn odd_groups(m: &Net, k: usize, s: u64, mut t: u64, both: u64, mixed: u64, ls: u64, e: *const v128, f: *const v128) -> u64 {
    let mut z = both;
    while z != 0 {
        let c = u64x2_extract_lane::<0>(spread64(u64x2_splat(z & z.wrapping_neg()), ls, e, f)); z &= !c;
        // the same fights come back in every cycle: the answer depends only on the inputs and on which nets take part
        let h = (s ^ c.wrapping_mul(0xC2B2AE3D27D4EB4F) ^ k as u64).wrapping_mul(0x9E3779B97F4A7C15) >> 54; let u = &mut *FI.add(h as usize);
        if u.s != s || u.c != c || u.k != k as u64 + 1 { let mut r = 0; clash(k, &[s, 0], m.wi, m.nw, m.cl, m.nd, 1, &c, &mut r); *u = Fought { s, c, r, k: k as u64 + 1 }; }
        t = t & !c | u.r;
    }
    let mut z = mixed;
    while z != 0 { let c = u64x2_extract_lane::<0>(spread64(u64x2_splat(z & z.wrapping_neg()), ls, e, f)); z &= !c; let mut r = 0; weigh(k, m.nd, 1, &c, &m.v, &mut r); t = t & !c | r; } t
}
/// nets c (w_ words) hang in the air with different values v: does 1 have more capacity than 0?   o = the nets that go to 1
#[inline(never)] unsafe fn weigh(k: usize, nd: *const u16, w_: usize, c: *const u64, v: *const u64, o: *mut u64) {
    let (mut c0, mut c1, mut n0, mut n1) = (0f32, 0f32, 0, 0); let mut q = 0;
    while q < w_ {
        let (all, one) = (*c.add(q), *c.add(q) & *v.add(q)); let nd = nd.add(64 * q); q += 1; let mut z = all & !one;
        while z != 0 { c0 += g!(CAP, g!(nd, z.trailing_zeros())); n0 += 1; z &= z - 1; } z = one; while z != 0 { c1 += g!(CAP, g!(nd, z.trailing_zeros())); n1 += 1; z &= z - 1; }
    }
    // so close that the order of adding could matter
    if (n0 > 2 || n1 > 2) && (c1 - c0).abs() <= (c0 + c1) * (1e-4 + 1e-6 * (n0 + n1) as f32) { return exactly(k, nd, w_, c, o); } q = 0;
    while q < w_ { *o.add(q) = if c1 > c0 { *c.add(q) } else { 0 }; q += 1; }
}
/// the answer of compute() for the nets c
#[inline(never)] unsafe fn exactly(k: usize, nd: *const u16, w_: usize, c: *const u64, o: *mut u64) {
    gather(k, SB); compute(k, SB, AB); let ni = (*CO.add(k)).ni;
    for q in 0..w_ {
        let mut z = *c.add(q); let mut r = 0;
        while z != 0 { let b = z.trailing_zeros(); z &= z - 1; if bit(AB, ni + g!(LIX, g!(nd, q as u32 * 64 + b)) as u32) != 0 { r |= 1 << b; } } *o.add(q) = r;
    }
}
/// nets c between two supplies: the voltages of a network of resistors decide.  Elimination that touches only what is not 0; the sums run in another order than in compute(), so a voltage that
/// comes out within 1e-7 of the middle is left to compute()
#[inline(never)] unsafe fn clash(k: usize, s: &[u64; 2], wi: *const Wire, nw: u32, cl: *const Class, nd: *const u16, w_: usize, c: *const u64, out: *mut u64) {
    let mut below = [0u32; 9]; let mut n = 0; for q in 0..w_ { *below.as_mut_ptr().add(q) = n; n += (*c.add(q)).count_ones(); } let n = n as usize;
    if n > 64 { return exactly(k, nd, w_, c, out); } let at = |p: usize| (*below.as_ptr().add(p >> 6) + (*c.add(p >> 6) & !(u64::MAX << (p & 63))).count_ones()) as usize;
    // equations of the network: a = matrix (only where the masks z say so), r = right side
    let (a, z, r) = (AMX.as_mut_ptr(), AMZ.as_mut_ptr(), AMR.as_mut_ptr()); let mut j = 0;
    while j < n { core::ptr::write_volatile(z.add(j), 1 << j); core::ptr::write_volatile(r.add(j), 0.0); core::ptr::write_volatile(a.add(j * 65), 0.0); j += 1; } let mut q = wi;
    let e = wi.add(nw as usize);
    while q != e {
        let l = &*q; q = q.add(1); let p = l.a as usize; if *c.add(p >> 6) >> (p & 63) & 1 == 0 { continue; } let mut y = 0f64; let mut t = cl.add(l.cl as usize);
        let f = t.add(l.n as usize); while t != f { if (*t).j == 255 || (*s.as_ptr().add((*t).j as usize >> 6 & 1) >> ((*t).j & 63) & 1) as u8 == (*t).ty { y += (*t).c; } t = t.add(1); }
        if y == 0.0 { continue; } let p = at(p); *a.add(p * 65) += y;
        if l.b as u32 >= SUP { if l.b & 1 != 0 { *r.add(p) += y; } } else {
            let o = at(l.b as usize); *a.add(o * 65) += y; let (p, o) = (p.min(o), p.max(o));
            if *z.add(p) >> o & 1 == 0 { *z.add(p) |= 1 << o; *a.add(p * 64 + o) = 0.0; } *a.add(p * 64 + o) -= y;
        }
    }
    for j in 0..n {
        if !(*a.add(j * 65) > 1e-6) { return exactly(k, nd, w_, c, out); } let p = 1.0 / *a.add(j * 65); *a.add(j * 65) = p; let up = *z.add(j) & (!1u64 << j); let mut x = up;
        while x != 0 {
            let i = x.trailing_zeros() as usize; let f = *a.add(j * 64 + i) * p; let mut y = x;
            while y != 0 {
                let k = y.trailing_zeros() as usize; y &= y - 1; if *z.add(i) >> k & 1 == 0 { *z.add(i) |= 1 << k; *a.add(i * 64 + k) = 0.0; } *a.add(i * 64 + k) -= f * *a.add(j * 64 + k);
            } *r.add(i) -= f * *r.add(j); x &= x - 1;
        }
    }
    // so close to the middle that rounding could matter
    let mut o = 0u64; let mut j = n;
    while j > 0 {
        j -= 1; let mut v = *r.add(j); let mut x = *z.add(j) & (!1u64 << j); while x != 0 { let i = x.trailing_zeros() as usize; x &= x - 1; v -= *a.add(j * 64 + i) * *r.add(i); }
        v *= *a.add(j * 65); *r.add(j) = v; if !((v - 0.5).abs() > 1e-7) { return exactly(k, nd, w_, c, out); } o |= ((v > 0.5) as u64) << j;
    }
    for q in 0..w_ { let mut z = *c.add(q); let mut r = 0; while z != 0 { if o & 1 != 0 { r |= z & z.wrapping_neg(); } o >>= 1; z &= z - 1; } *out.add(q) = r; }
}

// ---- up to 512 nets: lanes of 32 places
/// like build_net() with several words: chains of up to 32 nets, each in a lane of its own or together with others
unsafe fn build_wide(k: usize) -> bool {
    let h = (*CO.add(k)).thick; if h != 0 { return lay_wide(k, h == 2) < 1000; } let a = lay_wide(k, true); let b = lay_wide(k, false); (*CO.add(k)).thick = 1 + (a < b) as u8;
    if a < b { lay_wide(k, true); } if a.min(b) >= 1000 { (*CO.add(k)).thick = 0; } a.min(b) < 1000
}
unsafe fn lay_wide(k: usize, thick: bool) -> u32 {
    let c = &mut *CO.add(k); let nn = c.nn as usize; if nn > 512 { return 1000; } let mut z = (nn as u32 + 127) / 128;
    loop { if z > 4 { return 1000; } links(k); if chains(nn, 32, 32, 4 * z, thick) { break; } z += 1; } let nl = NL; if 9 * nn + nl > 6 * N + 3900 { return 1000; }
    let mut y = Parts { at: 0 }; y.take(core::mem::size_of::<Wide>());
    let (o_nd, o_tg, o_og, o_be, o_vs, o_gs, o_wi, o_cl) = (y.take(1024), y.take(4 * 130), y.take(4 * 260), y.take(16 * (NCL + 2)), y.take(144 * 48), y.take(144 * 64), y.take(12 * (nl + 2)), y.take(16 * (NCL + 2)));
    let o_dl = y.take(16 * 256 * z as usize); let (o_ev, o_es, o_eg) = (y.take(16 * 4 * 48), y.take(16 * 4 * 64), y.take(4 * (4 * 64 + 8))); let p = block(c, y.at + 256);
    let m = &mut *(p as *mut Wide); m.z = z; m.dl = p.add(o_dl) as *mut v128; m.ev = p.add(o_ev) as *mut v128; m.es = p.add(o_es) as *mut v128; m.eg = p.add(o_eg) as *mut u32;
    m.nd = p.add(o_nd) as *mut u16; m.tg = p.add(o_tg) as *mut u32; m.og = p.add(o_og) as *mut u32; m.be = p.add(o_be) as *mut Bits; m.vs = p.add(o_vs) as *mut Star4;
    m.gs = p.add(o_gs) as *mut Star4; m.wi = p.add(o_wi) as *mut Wire; m.cl = p.add(o_cl) as *mut Class; m.nw = nl as u32; keep(nn, m.wi, m.cl); let ps = |x: u32| place(nn, x);
    // where the bit of every link is: plane << 16 | place
    let wh: *mut u32 = W4.add(6 * nn); let mut leaf = [[0u64; 8]; 3];
    for q in 0..nl { let l = &*LK.add(q); g!(wh, q) = if l.b >= SUP { (1 + (l.b & 1)) << 16 | ps(l.a) } else if l.used == 1 { ps(l.a).min(ps(l.b)) } else { NO }; }
    // how many stars of their own the lanes have, by planes
    let mut stars = [[0u32; 16]; 3];
    loop {
        let lv = wh.add(nl); for q in 0..3 * nn { g!(lv, q) = 0; }
        for q in 0..nl {
            if g!(wh, q) != NO { continue; } let l = &*LK.add(q); let (pa, pb) = (ps(l.a) as usize, ps(l.b) as usize);
            for pl in 0..3 {
                g!(lv, pl * nn + l.a as usize) += (leaf[pl][pb >> 6] >> (pb & 63) & 1 == 0) as u32; g!(lv, pl * nn + l.b as usize) += (leaf[pl][pa >> 6] >> (pa & 63) & 1 == 0) as u32;
            }
        }
        let (mut bx, mut bp, mut bn) = (0, 0, 0); for q in 0..3 * nn { if g!(lv, q) > bn { bn = g!(lv, q); bx = (q % nn) as u32; bp = q / nn; } } if bn == 0 { break; }
        if m.nvs > 46 || m.ngs > 62 { return 1000; } let cp = ps(bx); let zero = u64x2(0, 0); let mut s = Star4 { l: [zero; 4], c: [zero; 4], p: 3 + bp as u32, at: cp }; let mut o = s;
        let (mut ns, mut no) = (0, 0); let set = |a: &mut [v128; 4], p: u32| { *(a.as_mut_ptr() as *mut u32).add(p as usize >> 5) |= 1 << (p & 31); };
        for q in 0..nl {
            if g!(wh, q) != NO { continue; } let l = &*LK.add(q); if l.a != bx && l.b != bx { continue; } let y = ps(if l.a == bx { l.b } else { l.a });
            let lf = &mut leaf[bp][y as usize >> 6]; if *lf >> (y & 63) & 1 != 0 { continue; } *lf |= 1 << (y & 63); g!(wh, q) = (3 + bp as u32) << 16 | y;
            if y >> 5 == cp >> 5 { set(&mut s.l, y); ns += 1; } else { set(&mut o.l, y); no += 1; }
        }
        if ns != 0 {
            let ln = cp as usize >> 5; let mut q = 0; let mut left = stars[bp][ln];
            loop {
                if q == m.nvs as usize { *m.vs.add(q) = Star4 { l: [zero; 4], c: [zero; 4], p: s.p, at: 0 }; m.nvs += 1; } if (*m.vs.add(q)).p == s.p { if left == 0 { break; } left -= 1; }
                q += 1;
            }
            stars[bp][ln] += 1; let v = &mut *m.vs.add(q); set(&mut v.c, cp); for j in 0..4 { v.l[j] = v128_or(v.l[j], s.l[j]); }
        }
        if no != 0 { set(&mut o.c, cp); *m.gs.add(m.ngs as usize) = o; m.ngs += 1; }
    }
    for q in 0..nl { if g!(wh, q) == NO { return 1000; } }
    // the masks: links of one transistor turn over with their input, links of several are put together from the inputs that are open
    let p0 = m.p0.as_mut_ptr() as *mut u64; let word = |h: u32| ((h >> 16) * 8 + ((h & 0xffff) >> 6)) as usize; let bitm = |h: u32| 1u64 << (h & 63); let mut n = 0u32;
    for q in 0..nl { let l = &*LK.add(q); let h = g!(wh, q); if l.fix || l.n == 1 && l.mp != [0; 2] { g!(p0, word(h)) |= bitm(h); } }
    for pass in 0..2 {
        for j in 0..128u32 {
            for ty in 0..2u32 {
                if pass == 0 && ty == 1 { continue; } if pass == 0 { g!(m.tg, j) = n; } else { g!(m.og, 2 * j + ty) = n; } let first = n;
                for q in 0..nl {
                    let l = &*LK.add(q); if l.fix { continue; } let (hn, hp) = (l.mn[j as usize >> 6] >> (j & 63) & 1 != 0, l.mp[j as usize >> 6] >> (j & 63) & 1 != 0);
                    if pass == 0 { if l.n != 1 || !(hn || hp) { continue; } } else if l.n == 1 || !(if ty == 1 { hn } else { hp }) { continue; } let h = g!(wh, q);
                    if h >> 16 >= 3 { m.sx[j as usize >> 6] |= 1 << (j & 63); }
                    if pass == 0 {
                        m.tm[j as usize >> 6] |= 1 << (j & 63);
                    } else {
                        let a = if ty == 1 { &mut m.mn } else { &mut m.mp }; a[j as usize >> 6] |= 1 << (j & 63); *(m.all.as_mut_ptr() as *mut u64).add(word(h)) |= bitm(h);
                        m.used |= 1 << (word(h) >> 1);
                    }
                    if pass == 1 && h >> 16 == 0 { *(m.dl.add(((2 * j + ty) * z) as usize) as *mut u64).add(word(h)) |= bitm(h); continue; } let mut e = first;
                    while e < n && (*m.be.add(e as usize)).w != word(h) as u32 { e += 1; } if e == n { *m.be.add(n as usize) = Bits { m: 0, w: word(h) as u32 }; n += 1; }
                    (*m.be.add(e as usize)).m |= bitm(h);
                }
            }
        }
        if pass == 0 { g!(m.tg, 128) = n; } else { g!(m.og, 256) = n; }
    }
    m.tb = remembers(k); c.tab = p as *mut u16;
    for j in 0..c.nn {
        let n = g!(LND, c.nd0 + j); let p = ps(j); g!(POS, n) = p; g!(m.nd, p) = n as u16; *(m.own.as_mut_ptr() as *mut u32).add(p as usize >> 5) |= 1 << (p & 31);
        if (*ND.add(n as usize)).fl & GATED != 0 { *(m.g.as_mut_ptr() as *mut u32).add(p as usize >> 5) |= 1 << (p & 31); }
    }
    let mut longest = 0; for q in 0..nn as u32 { longest = longest.max(chain_len(nn, q)); } m.deep = longest > 4; m.nvs * z + m.ngs * 4
}
// ---- a bus between two wide islands
/// looks for a bus that begins in island k
unsafe fn find_bus(k: usize) {
    let c = &*CO.add(k); if c.kind != WIDE || NBUS == 4 || remembers(k) { return; } let m = &mut *(c.tab as *mut Wide); if m.z != 1 { return; } let (mut to, mut n, mut dly) = (NIL, 0, 0);
    let feeds = |q: usize, x: u32| { let d = &*CO.add(q); let mut f = false; for e in 0..d.ni { f |= g!(LIN, d.in0 + e) == x; } f };
    for j in 0..c.nn {
        let x = g!(LND, c.nd0 + j); let nd = &*ND.add(x as usize); if nd.fl & GATED == 0 { continue; }
        if n == 0 { dly = nd.dly; for q in 0..NI { if q != k && (*CO.add(q)).kind == WIDE && !remembers(q) && feeds(q, x) { to = q as u16; } } if to == NIL { return; } }
        if nd.dly != dly || !feeds(to as usize, x) { return; } n += 1;
    }
    if n < 16 { return; } let d = &*CO.add(to as usize); let mut more = u64x2(0, 0);
    for j in 0..c.nn {
        let x = g!(LND, c.nd0 + j); if (*ND.add(x as usize)).fl & GATED == 0 { continue; } let mut f = false; for q in 0..NI { f |= q != to as usize && feeds(q, x); }
        if f { let p = g!(POS, x) as usize; g!(&mut more as *mut v128 as *mut u64, p >> 6) |= 1 << (p & 63); }
    }
    // the inputs of the other island get the numbers that the nets have here, the rest fills the gaps
    let mut free = !0u128 >> 1; let mut rest = 0;
    for e in 0..d.ni {
        let x = g!(LIN, d.in0 + e); if g!(RAIL, x) != 0 { continue; }
        if (*ND.add(x as usize)).isl == k as u16 { let p = g!(POS, x); if p > 126 { return; } free &= !(1 << p); } else { rest += 1; }
    }
    if free.count_ones() < rest { return; } let mut cares = [false; 2]; let gs = GS.add(d.gs0 as usize);
    for e in 0..d.ni {
        let x = g!(LIN, d.in0 + e); if g!(RAIL, x) != 0 { continue; }
        if (*ND.add(x as usize)).isl != k as u16 {
            g!(INB, d.in0 + e) = free.trailing_zeros() as u8; free &= free - 1;
        } else {
            g!(INB, d.in0 + e) = g!(POS, x) as u8; for v in 0..2u32 { cares[v as usize] |= g!(gs, 2 * e + v) != g!(gs, 2 * e + v + 1); }
        }
    }
    if !build_wide(to as usize) { (*CO.add(to as usize)).kind = SLOW; } let b = &mut *BUSES.as_mut_ptr().add(NBUS); NBUS += 1; b.k = k as u16; b.to = to; b.cares = cares; b.more = more;
    m.bus = b; let has = |p: usize| *(&more as *const v128 as *const u64).add(p >> 6) >> (p & 63) & 1 != 0; let mut above = u64x2(0, 0);
    for j in (0..c.nn).rev() {
        let x = g!(LND, c.nd0 + j); if (*ND.add(x as usize)).fl & GATED == 0 { continue; } let p = g!(POS, x) as usize;
        if has(p) { b.x[b.nx as usize] = x as u16; b.above[b.nx as usize] = above; b.nx += 1; } g!(&mut above as *mut v128 as *mut u64, p >> 6) |= 1 << (p & 63);
    }
}
/// everything has been loaded anew: the nets of the bus may travel together if both islands are as they were when the bus was found
unsafe fn bus_on(b: &mut Bus) {
    b.on = false; let (k, to) = (b.k as usize, b.to as usize); if (*IS.add(k)).kind != WIDE { return; } let (c, d) = (&*CO.add(k), &*CO.add(to));
    for e in 0..d.ni { let x = g!(LIN, d.in0 + e); if (*ND.add(x as usize)).isl == k as u16 && g!(INB, d.in0 + e) as u32 != g!(POS, x) { return; } }
    for j in 0..c.nn { let x = g!(LND, c.nd0 + j); g!(BPOS, x) = 255; let nd = &mut *ND.add(x as usize); if nd.fl & GATED != 0 { g!(BPOS, x) = g!(POS, x); nd.fl |= STRIP; } } b.on = true;
    (*(c.tab as *mut Wide)).bus = b;
}
/// some of the nets of a bus go another way now: new = they set out, off = they stay after all
#[inline(never)] unsafe fn bus_turn(b: *mut Bus, new: v128, off: v128, key: u32) {
    let bundle = BUNDLE.as_mut_ptr();
    if v128_any_true(off) {
        for q in 0..BUNDLES { let u = &mut *bundle.add(q); if u.bus == b { u.m = v128_andnot(u.m, off); if !v128_any_true(u.m) { unlink(BU0 + q as u32); u.bus = core::ptr::null_mut(); } } }
    }
    // no room for one more bundle
    if v128_any_true(new) {
        let mut q = 0; while q < BUNDLES && !(*bundle.add(q)).bus.is_null() { q += 1; } let c = &*CO.add((*b).k as usize);
        if q == BUNDLES {
            bus_off((*b).k as usize);
            for j in 0..c.nn { let x = g!(LND, c.nd0 + j); let p = g!(POS, x) as usize; if g!(&new as *const v128 as *const u64, p >> 6) >> (p & 63) & 1 != 0 { link(x, key); } } return;
        }
        let u = &mut *bundle.add(q); u.bus = b; u.m = new; let mut j = 0; while (*ND.add(g!(LND, c.nd0 + j) as usize)).fl & GATED == 0 { j += 1; } let x = &mut *ND.add(BU0 as usize + q);
        x.isl = (*b).k; x.dly = (*ND.add(g!(LND, c.nd0 + j) as usize)).dly; link(BU0 + q as u32, key);
    }
}
/// the moment of a bundle has come
#[inline(never)] unsafe fn bus_fire(n: u32) {
    let u = &mut *BUNDLE.as_mut_ptr().add((n - BU0) as usize); let b = &mut *u.bus; let m = u.m; u.bus = core::ptr::null_mut(); let i = &mut *IS.add(b.k as usize);
    let a = &mut *(i.tab as *mut Wide); let v = v128_xor(a.v[0], m); a.v[0] = v; let (m0, m1) = (u64x2_extract_lane::<0>(m), u64x2_extract_lane::<1>(m));
    i.p = i.p.wrapping_sub(m0.count_ones() + m1.count_ones()); let key = SEQ; SEQ = key.wrapping_add(STEP); let t = &mut *IS.add(b.to as usize); t.s[0] ^= m0; t.s[1] ^= m1;
    let rank = key.wrapping_add(b.to as u32); first(t, rank, BSTART);
    if b.cares[1] && v128_any_true(v128_and(m, v)) || b.cares[0] && v128_any_true(v128_andnot(m, v)) || t.p != 0 { queue(b.to); }
    if v128_any_true(v128_and(m, b.more)) { bus_more(b, m, v, key); } let mut c = m; let mut q = 0;
    while v128_any_true(c) { let p = b.tog.as_mut_ptr().add(q); let d = v128_and(*p, c); *p = v128_xor(*p, c); c = d; q += 1; } b.n += 1; if b.n == 255 { bus_count(b); }
}
/// the other places that nets of a bus go to; key: the rank of the first change of the bundle, the net with the highest number changes first
#[inline(never)] unsafe fn bus_more(b: &Bus, m: v128, v: v128, key: u32) {
    let has = |a: &v128, p: usize| *(a as *const v128 as *const u64).add(p >> 6) >> (p & 63) & 1 != 0;
    for j in 0..b.nx as usize {
        let x = b.x[j] as u32; let p = g!(BPOS, x) as usize; if !has(&m, p) { continue; }
        let key = if v128_any_true(v128_and(m, b.above[j])) { let k = SEQ; SEQ = k.wrapping_add(STEP); k } else { key }; let v = has(&v, p) as usize; let l = (*ND.add(x as usize)).us[v];
        let h = &*l; for q in 0..h.nv as usize { invert(*(l.add(1) as *const u16).add(q) as u32, v as u8 ^ 1, key); } let mut u = h.u as *const Use;
        while u != h.f {
            let r = &*u;
            if r.k != b.to {
                let mut e = u.add(1); while (*e.sub(1)).more == 1 { e = e.add(1); } if (u as usize) < h.e as usize { tell(u, e, e, key); } else { tell(u, u, e, key); } u = e;
            } else { u = u.add(1); }
        }
    }
}
/// brings the counts of changes into the nets
#[inline(never)] unsafe fn bus_count(b: &mut Bus) {
    if b.n == 0 { return; } b.n = 0; let c = &*CO.add(b.k as usize);
    for j in 0..c.nn {
        let x = g!(LND, c.nd0 + j); let p = g!(BPOS, x) as usize; if p > 127 { continue; } let mut z = 0;
        for q in 0..8 { z |= (*(b.tog.as_ptr().add(q) as *const u64).add(p >> 6) >> (p & 63) & 1) << q; } (*ND.add(x as usize)).tog += z as u32;
    }
    b.tog = [u64x2(0, 0); 8];
}
/// from now on the nets of the bus change one by one (until everything is loaded anew)
#[inline(never)] unsafe fn bus_off(k: usize) {
    for z in 0..NBUS {
        let b = &mut *BUSES.as_mut_ptr().add(z); if b.k as usize != k || !b.on { continue; } b.on = false; bus_count(b); let c = &*CO.add(k);
        for j in 0..c.nn { let x = g!(LND, c.nd0 + j); let nd = &mut *ND.add(x as usize); if nd.fl & GATED != 0 { v!(x) = 1 << (8 * value(x)); nd.fl &= !STRIP; } }
        for q in 0..BUNDLES {
            let u = &mut *BUNDLE.as_mut_ptr().add(q); if u.bus != b as *mut Bus { continue; } let e = *ND.add(BU0 as usize + q); unlink(BU0 + q as u32); u.bus = core::ptr::null_mut();
            for j in 0..c.nn {
                let x = g!(LND, c.nd0 + j); let p = g!(POS, x) as usize; if g!(&u.m as *const v128 as *const u64, p >> 6) >> (p & 63) & 1 == 0 { continue; } let now = NOW;
                NOW = (e.slot as u32).wrapping_sub((*ND.add(x as usize)).dly as u32); link(x, e.key); NOW = now;
            }
        }
    }
}
/// is one of the nets of the island a gate in the island itself?  Only then it pays to follow where its nets are going (T): the other inputs come and go in between
unsafe fn remembers(k: usize) -> bool { let c = &*CO.add(k); for j in 0..c.ni { if (*ND.add(g!(LIN, c.in0 + j) as usize)).isl == k as u16 { return true; } } false }
/// the links of several transistors: the masks of all inputs that conduct now, one over the other
#[inline(never)] unsafe fn wide_multi<const Z: usize>(m: &mut Wide) {
    let s = m.sa; let zero = u64x2(0, 0); let pm = m.pm.as_mut_ptr(); let rest = m.used & !15; let mut w_ = rest;
    while w_ != 0 { *pm.add(w_.trailing_zeros() as usize) = zero; w_ &= w_ - 1; } let pw = pm as *mut u64; let mut n = 0u32; let mut l = [zero; Z];
    'all: for q in 0..2usize {
        for ty in 0..2usize {
            let mut a = if ty == 1 { *s.as_ptr().add(q) & *m.mn.as_ptr().add(q) } else { !*s.as_ptr().add(q) & *m.mp.as_ptr().add(q) };
            while a != 0 {
                let j = 2 * (q * 64 + a.trailing_zeros() as usize) + ty; a &= a - 1; let d = m.dl.add(j * Z); for z in 0..Z { l[z] = v128_or(l[z], *d.add(z)); }
                if rest != 0 { let (mut b, e) = (m.be.add(g!(m.og, j) as usize), m.be.add(g!(m.og, j + 1) as usize)); while b != e { g!(pw, (*b).w) |= (*b).m; b = b.add(1); } }
                // all open: the other inputs cannot add anything
                n += 1;
                if n & 7 == 0 {
                    let mut d = zero; for z in 0..Z { d = v128_or(d, v128_xor(l[z], *m.all.as_ptr().add(z))); } if v128_any_true(d) { continue; } let mut w_ = rest;
                    while w_ != 0 { let z = w_.trailing_zeros() as usize; w_ &= w_ - 1; d = v128_or(d, v128_xor(*pm.add(z), *m.all.as_ptr().add(z))); } if !v128_any_true(d) { break 'all; }
                }
            }
        }
    }
    for z in 0..Z { *pm.add(z) = l[z]; }
}
/// the side links that conduct now: ev = stars inside the lanes, for every four lanes a list of its own, es = stars across the lanes with many open leaves, eg = the other links across the lanes one by one (two places)
#[inline(never)] unsafe fn wide_sides(m: &mut Wide) {
    m.ready = true; m.ns = 0; m.ng = 0; let zm = m.z as usize; let on = |m: &Wide, p: u32, z: usize| { let q = 4 * p as usize + z; v128_or(*m.pl.as_ptr().add(q), *m.pm.as_ptr().add(q)) };
    for z in 0..zm {
        let e0 = m.ev.add(48 * z); let mut e = e0;
        for q in 0..m.nvs as usize { let t = &*m.vs.add(q); let y = v128_and(on(m, t.p, z), t.l[z]); *e = v128_or(y, t.c[z]); e = e.add(v128_any_true(y) as usize); }
        m.nv[z] = e.offset_from(e0) as u32;
    }
    for q in 0..m.ngs as usize {
        let t = &*m.gs.add(q); let mut n = 0;
        for z in 0..zm { let y = v128_and(on(m, t.p, z), t.l[z]); n += u64x2_extract_lane::<0>(y).count_ones() + u64x2_extract_lane::<1>(y).count_ones(); } if n == 0 { continue; }
        if n > 4 { for z in 0..zm { *m.es.add(m.ns as usize * 4 + z) = v128_or(v128_and(on(m, t.p, z), t.l[z]), t.c[z]); } m.ns += 1; continue; }
        for z in 0..zm {
            let y = v128_and(on(m, t.p, z), t.l[z]);
            for (h, mut a) in [(0, u64x2_extract_lane::<0>(y)), (64, u64x2_extract_lane::<1>(y))] {
                while a != 0 { *m.eg.add(m.ng as usize) = t.at << 16 | (z as u32 * 128 + h + a.trailing_zeros()); m.ng += 1; a &= a - 1; }
            }
        }
    }
}
/// everything that hangs together with the nets r0 (and r1, if TWO), as spread64()
#[inline(always)]
unsafe fn spread_wide<const Z: usize, const TWO: bool>(m: &Wide, l: &[v128; Z], r0: &mut [v128; Z], r1: &mut [v128; Z]) {
    let zero = u64x2(0, 0); let deep = m.deep; let mut todo = [false; Z]; for z in 0..Z { todo[z] = v128_any_true(v128_or(r0[z], r1[z])); }
    loop {
        for z in 0..Z {
            if !todo[z] { continue; } let l = l[z]; let p2 = v128_and(l, u32x4_shr(l, 1)); let p4 = v128_and(p2, u32x4_shr(p2, 2)); let p8 = v128_and(p4, u32x4_shr(p4, 4));
            let p16 = v128_and(p8, u32x4_shr(p8, 8)); let e0 = m.ev.add(48 * z) as *const v128; let e1 = e0.add(m.nv[z] as usize); let (mut x, mut y) = (r0[z], r1[z]);
            let along = |mut x: v128| {
                x = v128_or(x, v128_xor(i32x4_add(l, v128_and(x, l)), l)); x = v128_or(x, v128_and(u32x4_shr(x, 1), l)); x = v128_or(x, v128_and(u32x4_shr(x, 2), p2));
                if deep { x = v128_or(x, v128_and(u32x4_shr(x, 4), p4)); x = v128_or(x, v128_and(u32x4_shr(x, 8), p8)); x = v128_or(x, v128_and(u32x4_shr(x, 16), p16)); } x
            };
            loop {
                x = along(x); if TWO { y = along(y); } let (u, v) = (x, y); let mut q = e0;
                while q != e1 {
                    let a = *q; q = q.add(1); x = v128_or(x, v128_andnot(a, i32x4_eq(v128_and(x, a), zero))); if TWO { y = v128_or(y, v128_andnot(a, i32x4_eq(v128_and(y, a), zero))); }
                }
                if !v128_any_true(v128_or(v128_xor(x, u), v128_xor(y, v))) { break; }
            }
            r0[z] = x; r1[z] = y;
        }
        if m.ng + m.ns == 0 { return; } let (w0, w1) = (*r0, *r1);
        for q in 0..m.ns as usize {
            let e = m.es.add(4 * q);
            for (k, r) in [&mut *r0, &mut *r1].into_iter().enumerate() {
                if k == 1 && !TWO { continue; } let mut h = zero; for z in 0..Z { h = v128_or(h, v128_and(r[z], *e.add(z))); }
                if v128_any_true(h) { for z in 0..Z { r[z] = v128_or(r[z], *e.add(z)); } }
            }
        }
        let (a, c) = (r0.as_mut_ptr() as *mut u32, r1.as_mut_ptr() as *mut u32); let mut q = m.eg as *const u32; let e = q.add(m.ng as usize);
        while q != e {
            let h = *q; q = q.add(1); let (wa, ba, wb, bb) = (h as usize >> 5 & 31, h & 31, h as usize >> 21 & 31, h >> 16 & 31); let h0 = (*a.add(wa) >> ba | *a.add(wb) >> bb) & 1;
            *a.add(wa) |= h0 << ba; *a.add(wb) |= h0 << bb; if TWO { let h1 = (*c.add(wa) >> ba | *c.add(wb) >> bb) & 1; *c.add(wa) |= h1 << ba; *c.add(wb) |= h1 << bb; }
        }
        let mut more = false; for z in 0..Z { let new = v128_any_true(v128_or(v128_xor(r0[z], w0[z]), v128_xor(r1[z], w1[z]))); todo[z] = new; more |= new; } if !more { return; }
    }
}
/// where are the nets of a wide island going?   As ask_net(), with registers of four lanes
#[inline(never)]
unsafe fn ask_wide<const Z: usize>(i: &mut Isl, k: usize, key: u32) {
    let m = &mut *(i.tab as *mut Wide); let s = [i.s[0], i.s[1] & !(1 << 63)]; let zero = u64x2(0, 0); let pl = m.pl.as_mut_ptr() as *mut u64; let (mut again, mut sides) = (0, 0);
    #[cfg(check)] check0(k);
    for q in 0..2 {
        let d = s[q] ^ m.sa[q]; again |= d & (m.mn[q] | m.mp[q]); sides |= d & m.sx[q]; let mut d = d & m.tm[q];
        while d != 0 {
            let j = q * 64 + d.trailing_zeros() as usize; d &= d - 1; let (mut b, e) = (m.be.add(g!(m.tg, j) as usize), m.be.add(g!(m.tg, j + 1) as usize));
            while b != e { g!(pl, (*b).w) ^= (*b).m; b = b.add(1); }
        }
    }
    m.sa = s; if again != 0 { wide_multi::<Z>(m); } if sides != 0 || !m.ready { wide_sides(m); } let mut l = [zero; Z]; let (mut r0, mut r1) = (l, l);
    let (pl, pm) = (m.pl.as_ptr(), m.pm.as_ptr());
    for z in 0..Z { l[z] = v128_or(*pl.add(z), *pm.add(z)); r0[z] = v128_or(*pl.add(4 + z), *pm.add(4 + z)); r1[z] = v128_or(*pl.add(8 + z), *pm.add(8 + z)); }
    spread_wide::<Z, true>(m, &l, &mut r0, &mut r1); let (mut t, mut both, mut mixed, mut fl) = ([zero; Z], [zero; Z], [zero; Z], [zero; Z]); let (mut any, mut fight) = (zero, zero);
    for z in 0..Z {
        let v = m.v[z]; both[z] = v128_and(r0[z], r1[z]); fight = v128_or(fight, both[z]); let f = v128_andnot(m.own[z], v128_or(r0[z], r1[z])); fl[z] = f;
        t[z] = v128_or(v128_andnot(r1[z], r0[z]), v128_and(v, f)); if !v128_any_true(f) { continue; } let mut x = v128_and(v128_and(l[z], f), v128_xor(v, u32x4_shr(v, 1)));
        let mut q = m.ev.add(48 * z) as *const v128; let e = q.add(m.nv[z] as usize);
        while q != e { let a = *q; q = q.add(1); let none = v128_or(i32x4_eq(v128_and(a, v), zero), i32x4_eq(v128_andnot(a, v), zero)); x = v128_or(x, v128_andnot(v128_and(a, f), none)); }
        mixed[z] = x;
    }
    for q in 0..m.ns as usize {
        let e = m.es.add(4 * q); let (mut a, mut b) = (zero, zero); for z in 0..Z { a = v128_or(a, v128_and(*e.add(z), m.v[z])); b = v128_or(b, v128_andnot(*e.add(z), m.v[z])); }
        if v128_any_true(a) && v128_any_true(b) { for z in 0..Z { mixed[z] = v128_or(mixed[z], v128_and(*e.add(z), fl[z])); } }
    }
    {
        let (v, f, o) = (m.v.as_ptr() as *const u32, fl.as_ptr() as *const u32, mixed.as_mut_ptr() as *mut u32); let mut q = m.eg as *const u32; let e = q.add(m.ng as usize);
        while q != e {
            let h = *q; q = q.add(1); let (wa, ba, wb, bb) = (h as usize >> 5 & 31, h & 31, h as usize >> 21 & 31, h >> 16 & 31);
            *o.add(wa) |= ((*v.add(wa) >> ba ^ *v.add(wb) >> bb) & (*f.add(wa) >> ba) & 1) << ba;
        }
    }
    for z in 0..Z { any = v128_or(any, mixed[z]); } let fight = v128_any_true(fight);
    if fight || v128_any_true(any) {
        for (set, fights) in [(&mut both, true), (&mut mixed, false)] {
            loop {
                let w_ = set.as_ptr() as *const u64; let mut q = 0; while q < 2 * Z && g!(w_, q) == 0 { q += 1; } if q == 2 * Z { break; } let (mut c, mut no) = ([zero; Z], [zero; Z]);
                *(c.as_mut_ptr() as *mut u64).add(q) = g!(w_, q) & g!(w_, q).wrapping_neg(); spread_wide::<Z, false>(m, &l, &mut c, &mut no);
                let (cw, o) = (c.as_ptr() as *const u64, no.as_mut_ptr() as *mut u64);
                if fights { clash(k, &s, m.wi, m.nw, m.cl, m.nd, 2 * Z, cw, o); } else { weigh(k, m.nd, 2 * Z, cw, m.v.as_ptr() as *const u64, o); }
                for z in 0..Z { set[z] = v128_andnot(set[z], c[z]); t[z] = v128_or(v128_andnot(t[z], c[z]), no[z]); }
            }
        }
    }
    let mut p = 0;
    for z in 0..Z {
        let y = v128_xor(t[z], m.t[z]); m.t[z] = t[z]; let q = v128_andnot(y, m.g[z]); let v = v128_xor(m.v[z], q); m.v[z] = v; let u = v128_and(v128_xor(t[z], v), m.g[z]);
        p += u64x2_extract_lane::<0>(u).count_ones() + u64x2_extract_lane::<1>(u).count_ones();
        if m.tb || QUIET {
            for (h, mut a) in [(0, u64x2_extract_lane::<0>(q)), (64, u64x2_extract_lane::<1>(q))] {
                while a != 0 { let n = g!(m.nd, z as u32 * 128 + h + a.trailing_zeros()) as u32; a &= a - 1; if m.tb { goes(n, t!(n) ^ 1); } if QUIET { (*ND.add(n as usize)).tog += 1; } }
            }
        }
        let mut y = v128_and(y, m.g[z]);
        if Z == 1 && !m.bus.is_null() && (*m.bus).on && v128_any_true(y) { let was = v128_xor(v128_xor(t[z], y), v); bus_turn(m.bus, v128_andnot(y, was), v128_and(y, was), key); y = zero; }
        for (h, mut a) in [(0, u64x2_extract_lane::<0>(y)), (64, u64x2_extract_lane::<1>(y))] {
            while a != 0 {
                let n = g!(m.nd, z as u32 * 128 + h + a.trailing_zeros()) as u32; a &= a - 1; if (*ND.add(n as usize)).fl & MEMBER != 0 { goes(n, t!(n) ^ 1); t!(n) ^= 1; } turn(n, key);
            }
        }
    }
    i.p = p | if fight { HOTF } else { 0 }; #[cfg(check)] check1w(k);
}

/// the answer to a question that has not been asked before: walk through the conducting transistors of the island; 1 if somewhere two levels fight
#[inline(never)]
unsafe fn compute(k: usize, s: *const u64, out: *mut u64) -> u32 {
    let co = &*CO.add(k); let (n, ni) = (co.nn, co.ni);
    let (a, b, gs, cs, ce, ix, seen, gr) = (TA.add(co.tr0 as usize), TB.add(co.tr0 as usize), GS.add(co.gs0 as usize), W_CS, W_CE, W_IX, W_SEEN, W_GR); let mut m = 0u32; let mut fi = 0;
    DONE += 1.0; core::ptr::write_bytes(cs, 0, n as usize + 2); core::ptr::write_bytes(seen, 0, n as usize); core::ptr::write_bytes(out, 0, co.kw as usize);
    for x in 0..ni {
        let q = 2 * x + bit(s, x);
        for j in g!(gs, q)..g!(gs, q + 1) {
            if CUTS != 0 && g!(CUT, g!(LTR, co.tr0 + j)) != 0 { continue; } g!(W_ON, m) = j; m += 1; let (l, r) = (g!(a, j) as u32, g!(b, j) as u32); if l < 0x8000 { g!(cs, l + 1) += 1; }
            if r < 0x8000 { g!(cs, r + 1) += 1; }
        }
    }
    if CUTS != 0 {
        for j in 0..co.ntr {
            if g!(CUT, g!(LTR, co.tr0 + j)) == 2 {
                g!(W_ON, m) = j; m += 1; let (l, r) = (g!(a, j) as u32, g!(b, j) as u32); if l < 0x8000 { g!(cs, l + 1) += 1; } if r < 0x8000 { g!(cs, r + 1) += 1; }
            }
        }
    }
    for x in 0..n { g!(cs, x + 1) += g!(cs, x); g!(ix, x) = g!(cs, x); }
    for x in 0..m { let j = g!(W_ON, x); for v in [g!(a, j), g!(b, j)] { if v < 0x8000 { g!(ce, g!(ix, v)) = j; g!(ix, v) += 1; } } }
    let far = |e: u32, x: u32| -> u32 { if g!(a, e) as u32 == x { g!(b, e) as u32 } else { g!(a, e) as u32 } };
    let level = |o: u32| -> bool { o == 0xffff || (o < 0xfffe && bit(s, o & 0x7fff) == 1) };
    for f in 0..n {
        if g!(seen, f) != 0 { continue; } let (mut c, mut sp, mut d0, mut d1) = (0u32, 1u32, false, false); g!(W_ST, 0) = f; g!(seen, f) = 1;
        while sp > 0 {
            sp -= 1; let x = g!(W_ST, sp); g!(gr, c) = x; c += 1;
            for k in g!(cs, x)..g!(cs, x + 1) {
                let o = far(g!(ce, k), x); if o >= 0x8000 { if level(o) { d1 = true } else { d0 = true } } else if g!(seen, o) == 0 { g!(seen, o) = 1; g!(W_ST, sp) = o; sp += 1; }
            }
        }
        if d0 && d1 {
            fi = 1; let (z, wd) = (c as usize, c as usize + 1); let m = matrix(z); for j in 0..c { g!(ix, g!(gr, j)) = j; }
            for j in 0..z {
                let x = g!(gr, j); let r = m.add(j * wd);
                for k in g!(cs, x)..g!(cs, x + 1) {
                    let e = g!(ce, k); let o = far(e, x); let q = g!(TRS, g!(LTR, co.tr0 + e)).c as f64; if o == x { continue; } g!(r, j) += q;
                    if o >= 0x8000 { if level(o) { g!(r, z) += q; } } else { g!(r, g!(ix, o)) -= q; }
                }
                if g!(r, j) == 0.0 { g!(r, j) = 1e-9; }
            }
            network(m, z); for j in 0..c { if g!(W_V, j) > 0.5 { flip(out, ni + g!(gr, j)); } } continue;
        }
        let v = if d0 || d1 { d1 } else {
            let (mut c0, mut c1) = (0f32, 0f32); for j in 0..c { let x = g!(gr, j); let q = g!(CAP, g!(LND, co.nd0 + x)); if bit(s, ni + x) == 1 { c1 += q } else { c0 += q } } c1 > c0
        };
        if v { for j in 0..c { flip(out, ni + g!(gr, j)); } }
    }
    fi
}
unsafe fn matrix(z: usize) -> *mut f64 { if AMAX < z { AMAX = z; AMAT = arr(z * (z + 1)); } core::ptr::write_bytes(AMAT, 0, z * (z + 1)); AMAT }
/// a network of resistors: the voltages of z nets (W_V) from the equations m
unsafe fn network(m: *mut f64, z: usize) {
    let wd = z + 1;
    for j in 0..z {
        let p = g!(m, j * wd + j); if p.abs() < 1e-12 { continue; }
        for r in j + 1..z { let f = g!(m, r * wd + j) / p; if f == 0.0 { continue; } for k in j..=z { g!(m, r * wd + k) -= f * g!(m, j * wd + k); } }
    }
    for j in (0..z).rev() {
        let mut v = g!(m, j * wd + z); for k in j + 1..z { v -= g!(m, j * wd + k) * g!(W_V, k); } let p = g!(m, j * wd + j); g!(W_V, j) = if p.abs() < 1e-12 { 0.5 } else { v / p };
    }
}

// ------------------------------------------------------------------------------------------------ looks
/// a new question of a small island.  The answer: which of its nets are not where they should be
#[inline(never)] unsafe fn learn(k: usize) -> u32 {
    let (i, c) = (&mut *IS.add(k), &*CO.add(k)); gather(k, SB); let f = compute(k, SB, AB); let h = i.tab; let b = g!(h, 1) as u32; let mut d = 0;
    for j in 0..c.nn { d |= (bit(SB, c.ni + j) ^ bit(AB, c.ni + j)) << (b + j); } let e = d | f * FIGHT | KNOWN; g!(h, 16 + i.s[0] as u32) = e as u16; e
}
/// where are the nets of a small island going?   The string is the number of the answer
#[inline(never)] unsafe fn ask_small(i: &mut Isl, k: usize, key: u32) {
    let h = i.tab; let mut e = g!(h, 16 + i.s[0] as u32) as u32; if e & KNOWN == 0 { e = learn(k); } let gm = g!(h, 0) as u32; let p = i.p & 0x3fff; let want = e & gm; let mut c = want ^ p;
    i.p = want | (e & FIGHT) << 16; let mut q = e & (FIGHT - 1) & !gm;
    if q != 0 { i.s[0] ^= q as u64; while q != 0 { let n = g!(h, 2 + q.trailing_zeros()) as usize; q &= q - 1; v!(n) ^= 0x101; t!(n) ^= 1; if QUIET { (*ND.add(n)).tog += 1; } } }
    while c != 0 { let b = c.trailing_zeros(); c &= c - 1; let n = g!(h, 2 + b) as u32; t!(n) ^= 1; if p >> b & 1 != 0 { unlink(n); } else { link(n, key); } }
}
/// the slow way: the whole island, transistor by transistor
#[inline(never)] unsafe fn ask_slow(i: &mut Isl, k: usize, key: u32) {
    let c = &*CO.add(k); gather(k, SB); compute(k, SB, AB);
    for j in 0..c.nn {
        let n = g!(LND, c.nd0 + j); let o = bit(AB, c.ni + j) as u8; let x = &mut *ND.add(n as usize);
        if x.fl & GATED == 0 {
            if val(n) as u8 != o { v!(n) ^= 0x101; if QUIET { x.tog += 1; } } goes(n, o);
        } else if tn!(n) != o {
            goes(n, o); if x.fl & PEND != 0 { unlink(n); i.p -= 1; } if val(n) as u8 != o { link(n, key); i.p += 1; }
        }
    }
}
/// net n is going to o.  An input that joins more than PAIRS pairs of nets has a group instead of a use for every pair: the group counts how many of its pairs go to different levels, and its
/// byte in T (place VB + its number) says whether there are any
unsafe fn goes(n: u32, o: u8) {
    if tn!(n) == o { return; } tn!(n) = o;
    if (*ND.add(n as usize)).fl & MEMBER != 0 {
        for q in g!(GM0, n)..g!(GM0, n + 1) {
            let m = g!(GM, q); let r = m as usize & 0xffff; if t!(m >> 16) != o { g!(GC, r) += 1; } else { g!(GC, r) -= 1; } t!(VB as usize + r) = (g!(GC, r) != 0) as u8;
        }
    }
}
/// a look at an island; whatever sets out gets the rank key
#[inline(always)] unsafe fn ask(i: *mut Isl, k: usize, key: u32) {
    let i = &mut *i; if i.kind == SMALL { return ask_small(i, k, key); } if i.kind == NET { return ask_net(i, k, key); } ask_other(i, k, key)
}
#[inline(never)] unsafe fn ask_other(i: &mut Isl, k: usize, key: u32) {
    match i.kind {
        WIDE => match (*(i.tab as *const Wide)).z { 1 => ask_wide::<1>(i, k, key), 2 => ask_wide::<2>(i, k, key), 3 => ask_wide::<3>(i, k, key), _ => ask_wide::<4>(i, k, key) }, INV => {
            let c = &*CO.add(k); let mut v = 0; for j in 0..c.ni { let x = g!(LIN, c.in0 + j); if g!(RAIL, x) == 0 { v = value(x) as u32; } }
            invert(g!(LND, c.nd0), v as u8 ^ 1, key.wrapping_sub(k as u32));
        }
        _ => ask_slow(i, k, key)
    }
}
/// the input of the inverter with the output n has changed: n is going to t
#[inline(never)] unsafe fn invert(n: u32, t: u8, key: u32) {
    let x = &*ND.add(n as usize); let key = key.wrapping_add(x.isl as u32); if x.fl & BROKEN != 0 { first(IS.add(x.isl as usize), key, BSTART); queue(x.isl); return; }
    if t!(n) != t { t!(n) = t; if x.fl & PEND != 0 { unlink(n); } else { link(n, key); } }
}
/// looks at all islands where something happened that matters
#[inline(never)] unsafe fn evaluate() {
    let n = NC; NC = 0; ASKED += n as f64; let (mut q, is) = (CQ as *const u16, IS); let e = q.add(n);
    while q != e { let k = *q as usize; q = q.add(1); let i = &mut *is.add(k); i.care = 0; let key = i.first; ask(i, k, key); }
}
/// in the middle of a moment: islands that were touched and whose own nets still have a change due at this very moment are looked at now (the look may cancel it: the first of two simultaneous changes wins, as in a latch)
#[inline(never)]
unsafe fn races(slot: usize) {
    let m = NHOT; NHOT = 0;
    for h in 0..m {
        let k = g!(HOT, h); let mut n = HEADS[slot]; while n != NIL && (*ND.add(n as usize)).isl != k { n = (*ND.add(n as usize)).next; } if n == NIL { continue; } let mut q = 0;
        while g!(CQ, q) != k { q += 1; } NC -= 1; while q < NC { g!(CQ, q) = g!(CQ, q + 1); q += 1; } ASKED += 1.0; let i = &mut *IS.add(k as usize); i.care = 0;
        i.first = BSTART.wrapping_sub(1); ask(i, k as usize, RACE); RACE = RACE.wrapping_add(1);
    }
}
/// puts an island in the line.  If nets of its own are on their way, one of them may be due at this very moment: then it must be looked at before that happens, see races()
#[inline(always)]
unsafe fn queue(k: u16) {
    let i = &mut *IS.add(k as usize); if i.care != 0 { return; } i.care = 1; g!(CQ, NC) = k; NC += 1;
    if i.p != 0 { let mut n = HEADS[NOW as usize & (WHEEL - 1)]; while n != NIL { let x = &*ND.add(n as usize); if x.isl == k { g!(HOT, NHOT) = k; NHOT += 1; break; } n = x.next; } }
}
/// the answers of a small island are not true any more
unsafe fn forget(k: usize) { let c = &*CO.add(k); if c.kind == SMALL { core::ptr::write_bytes(c.tab.add(16), 0, 1usize << (g!(c.tab, 1) as u32 + c.nn)); } }
/// a wire has changed: the islands it goes to (u..e, and e..f with their second word).  An island is looked at if this change joins nets that are going to different levels, or if anything in it
/// is on its way or fights.  Alone: nothing else changes at this moment, so every island can be looked at on the spot
#[inline(never)]
unsafe fn tell_alone(mut u: *const Use, e: *const Use, f: *const Use, key: u32) {
    let mut need = 0u32;
    while u != e {
        let r = &*u; let i = r.i; (*i).s[0] ^= 1 << r.b;
        if (t!(r.x) ^ t!(r.y)) as u32 | (*i).p | need != 0 {
            need = r.more as u32 & 1; if need == 0 { if r.more != 0 { rail(r.k as usize); } ASKED += 1.0; ask(i, r.k as usize, key.wrapping_add(r.k as u32)); }
        }
        u = next(u);
    }
    while u != f {
        let r = &*u; let i = r.i; *(*i).s.as_mut_ptr().add(r.b as usize >> 6 & 1) ^= 1 << (r.b & 63);
        if (t!(r.x) ^ t!(r.y)) as u32 | (*i).p | need != 0 { need = r.more as u32 & 1; if need == 0 { ASKED += 1.0; ask(i, r.k as usize, key.wrapping_add(r.k as u32)); } } u = next(u);
    }
}
/// the same while other changes of this moment are still to come: the islands stand in line until the moment is over
#[inline(never)]
unsafe fn tell(mut u: *const Use, e: *const Use, f: *const Use, key: u32) {
    let bs = BSTART;
    while u != e { let r = &*u; let i = r.i; (*i).s[0] ^= 1 << r.b; first(i, key.wrapping_add(r.k as u32), bs); if (t!(r.x) ^ t!(r.y)) as u32 | (*i).p != 0 { matters(r); } u = next(u); }
    while u != f {
        let r = &*u; let i = r.i; *(*i).s.as_mut_ptr().add(r.b as usize >> 6 & 1) ^= 1 << (r.b & 63); first(i, key.wrapping_add(r.k as u32), bs);
        if (t!(r.x) ^ t!(r.y)) as u32 | (*i).p != 0 { matters(r); } u = next(u);
    }
}
/// the next use.  The step is read from memory although it is always the same: if the compiler knew it, it would split every address in the loop into sums, a tenth more work
#[inline(always)] unsafe fn next(u: *const Use) -> *const Use { u.byte_add(core::ptr::read_volatile(core::ptr::addr_of!(STEP12))) }
/// a change that may matter to the island
#[inline(always)] unsafe fn matters(r: &Use) { let i = r.i; if (*i).p != 0 || r.more > 1 { return care(r); } if (*i).care == 0 { (*i).care = 1; g!(CQ, NC) = r.k; NC += 1; } }
/// the rarer cases: a supply moves, or nets of the island are on their way
#[inline(never)] unsafe fn care(r: &Use) { if r.more > 1 { rail(r.k as usize); } queue(r.k); }
/// notes the rank of the first touch since the last look (without a branch: whether it is the first one cannot be foreseen)
#[inline(always)] unsafe fn first(i: *mut Isl, rank: u32, bs: u32) { let f = (*i).first; let old = (f.wrapping_sub(bs) as i32 >> 31) as u32; (*i).first = f ^ (f ^ rank) & old; }
/// the moment has come: the net changes
#[inline(always)]
unsafe fn fire<const ALONE: bool>(n: u32) {
    let x = &mut *ND.add(n as usize); let w_ = v!(n) ^ 0x101; v!(n) = w_; let v = w_ as usize >> 8; x.tog += 1; let fl = x.fl; x.fl = fl & !PEND; *x.vw ^= 1 << x.vb;
    let i = &mut *IS.add(x.isl as usize); i.p = i.p.wrapping_sub(x.pm as u32); if fl & ODDN != 0 { g!(DV, n) = tn!(n); } let key = SEQ; SEQ = key.wrapping_add(STEP);
    let l = *x.us.as_ptr().add(v) as *const List; let h = &*l;
    if h.nv != 0 { let mut a = l.add(1) as *const u16; let e = a.add(h.nv as usize); while a != e { invert(*a as u32, v as u8 ^ 1, key); a = a.add(1); } }
    if h.u != h.f { if ALONE { tell_alone(h.u, h.e, h.f, key); } else { tell(h.u, h.e, h.f, key); } }
}
/// drives an input or a supply; before the first settle this also declares it as driven
#[no_mangle]
pub unsafe extern "C" fn drive(n: u32, v: i32) {
    let x = &mut *ND.add(n as usize); g!(DRV, n) = v as i8; let v = (v != 0) as u8; let mine = BUILT && x.isl != NIL;
    let cur = if mine && (x.fl & ODDN != 0 || x.fl & GATED == 0) { g!(DV, n) } else { value(n) }; if cur == v { return; } if !BUILT { v!(n) = 1 << (8 * v); return; } x.tog += 1;
    g!(DV, n) = v;
    // not an input at all, but a net of an island that somebody forces for a moment
    if mine { slow(x.isl as usize); x.fl |= ODDN; v!(n) ^= 0x101; } else { v!(n) ^= 0x101; if x.fl & GATED != 0 { t!(n) = v; if g!(LEV, n) != 0 { g!(LEV, n) = 1 + v; } } }
    let l = x.us[val(n) as usize] as *const List; let key = SEQ; SEQ = key.wrapping_add(STEP);
    for q in 0..(*l).nv as usize { let k = (*ND.add(*(l.add(1) as *const u16).add(q) as usize)).isl; first(IS.add(k as usize), key.wrapping_add(k as u32), BSTART); queue(k); }
    tell((*l).u, (*l).e, (*l).f, key);
}
/// from now on (until everything is loaded anew) nothing is taken for granted in this island: every change of an input leads to a complete look
unsafe fn slow(k: usize) {
    let (i, c) = (&mut *IS.add(k), &mut *CO.add(k)); c.odd = true; if i.kind == SLOW { return; } bus_off(k); unload(k); i.kind = SLOW; i.p = ODD;
    for j in 0..c.nn {
        let x = &mut *ND.add(g!(LND, c.nd0 + j) as usize); x.fl &= !STRIP; x.pm = 1; if c.kind == INV { x.fl |= BROKEN; } x.vw = &mut DUMMY; x.vb = 0; i.p += (x.fl & PEND) as u32;
    }
}
/// a supply moves: masks and tables were made for the old level
#[inline(never)] unsafe fn rail(k: usize) { (*CO.add(k)).kind = SLOW; slow(k); }
/// runs until nothing is pending; 1 if that took longer than max time units
#[no_mangle]
pub unsafe extern "C" fn settle(max: u32) -> u32 {
    if !BUILT { build(); } let t0 = NOW; let nds = ND;
    loop {
        #[cfg(check)] check(); if NC != 0 { evaluate(); } BSTART = SEQ; NHOT = 0;
        if SEQ.wrapping_sub(SWEPT) > 1 << 30 { SWEPT = SEQ; for k in 0..NI { (*IS.add(k)).first = SEQ.wrapping_sub(1); } } let s = NOW.wrapping_add(1);
        let (q, r) = (s as usize >> 6 & 15, s & 63); let m = BM[q] >> r | BM[(q + 1) & 15] << 1 << (63 - r); let d = if m != 0 { 1 + m.trailing_zeros() } else { later(s) };
        if d == 0 { return 0; } if NOW.wrapping_sub(t0) + d > max { NOW = t0.wrapping_add(max); return 1; } NOW = NOW.wrapping_add(d); let at = NOW as usize & (WHEEL - 1);
        BM[at >> 6] &= !(1 << (at & 63)); let mut n = HEADS[at]; let mut nx = (*nds.add(n as usize)).next; HEADS[at] = nx;
        // looks in the middle of this moment rank before all others of the moment
        if nx == NIL { if n as u32 >= BU0 { bus_fire(n as u32); } else { fire::<true>(n as u32); } continue; } RACE = SEQ; SEQ = SEQ.wrapping_add(1 << 14);
        loop {
            let g = (*nds.add(n as usize)).key; if n as u32 >= BU0 { bus_fire(n as u32); } else { fire::<false>(n as u32); } nx = HEADS[at]; if nx == NIL { break; }
            if NHOT != 0 && (*nds.add(nx as usize)).key != g { races(at); nx = HEADS[at]; if nx == NIL { break; } } n = nx; HEADS[at] = (*nds.add(n as usize)).next;
        }
    }
}
/// how long until the next moment, if that is more than 64 units away; 0 = nothing is on its way
#[inline(never)] unsafe fn later(s: u32) -> u32 {
    for j in 0..17 {
        let q = (s as usize >> 6) + j & 15; let m = if j == 0 { BM[q] >> (s & 63) << (s & 63) } else if j == 16 { BM[q] & !(u64::MAX << (s & 63)) } else { BM[q] };
        if m != 0 { return (q as u32 * 64 + m.trailing_zeros()).wrapping_sub(s) % WHEEL as u32 + 1; }
    }
    0
}
/// brings the values and the counts of changes of all nets into two plain arrays and returns the first one
#[no_mangle] pub unsafe extern "C" fn vals() -> *const u8 {
    for z in 0..NBUS { bus_count(&mut *BUSES.as_mut_ptr().add(z)); } for n in 0..N as u32 { g!(VAL, n) = value(n); g!(TOG, n) = (*ND.add(n as usize)).tog; } VAL
}
#[no_mangle] pub unsafe extern "C" fn get(n: u32) -> u32 { value(n) as u32 }
#[no_mangle] pub unsafe extern "C" fn toggles() -> *mut u32 { TOG }
/// takes the values of all nets from the array of vals()
#[no_mangle] pub unsafe extern "C" fn set_all() {
    for n in 0..N { let v = if g!(DRV, n) >= 0 { g!(DRV, n) as u8 } else { g!(VAL, n) }; v!(n) = 1 << (8 * (v != 0) as u32); } if BUILT { load_state(); }
}
#[no_mangle] pub unsafe extern "C" fn count_quiet(v: u32) { QUIET = v != 0; }
/// breaks a transistor of the running chip: 0 = whole again, 1 = taken out (never conducts), 2 = burnt through (always conducts); the masks of its island are made anew (an inverter with a
/// broken transistor is walked through every time)
#[no_mangle]
pub unsafe extern "C" fn cut(t: u32, mode: u32) {
    if t as usize >= NT { return; } let old = g!(CUT, t); if old as u32 == mode { return; } g!(CUT, t) = mode as u8; if old == 0 { CUTS += 1; } else if mode == 0 { CUTS -= 1; }
    if BUILT { core::ptr::write_bytes(FI, 0, 1024); }
    for k in 0..NI {
        let c = &mut *CO.add(k);
        for j in 0..c.ntr {
            if g!(LTR, c.tr0 + j) == t {
                if old == 0 { c.cuts += 1; } else if mode == 0 { c.cuts -= 1; } bus_off(k); forget(k); unload(k);
                if c.kind == NET { if build_net(k) { members(k); } else { (*CO.add(k)).kind = SLOW; } } else if c.kind == WIDE && !build_wide(k) { (*CO.add(k)).kind = SLOW; } load(k);
                touch(k); for z in 0..NBUS { let b = &mut *BUSES.as_mut_ptr().add(z); if !b.on && (*IS.add(b.k as usize)).p == 0 { bus_on(b); } } return;
            }
        }
    }
}
#[no_mangle] pub unsafe extern "C" fn cuts() -> u32 { CUTS }
/// asked = looks at islands (the outputs of inverters do not count), computed = walks through a whole island: new questions of small islands, hard cases, forced islands
#[no_mangle] pub unsafe extern "C" fn asked() -> f64 { ASKED }
#[no_mangle] pub unsafe extern "C" fn computed() -> f64 { DONE }

// ---- the self-check (only with --cfg check; many times slower): every look is compared with compute(), BADC counts the differences; before every step of time compute() also walks through the
// islands that were not asked, BADS counts those that should have been
#[cfg(check)] static mut BADC: u32 = 0;
#[cfg(check)] static mut BADS: u32 = 0;
#[cfg(check)] static mut SB2: [u64; 64] = [0; 64];
#[cfg(check)] static mut AB2: [u64; 64] = [0; 64];
#[cfg(check)] #[no_mangle] pub unsafe extern "C" fn badc() -> u32 { BADC }
#[cfg(check)] #[no_mangle] pub unsafe extern "C" fn bads() -> u32 { BADS }
#[cfg(check)] static mut CHECKING: bool = true;
#[cfg(check)] #[no_mangle] pub unsafe extern "C" fn checking(v: u32) { CHECKING = v != 0; }
#[cfg(check)] unsafe fn check0(k: usize) { gather(k, SB2.as_mut_ptr()); compute(k, SB2.as_ptr(), AB2.as_mut_ptr()); }
#[cfg(check)] unsafe fn check1w(k: usize) {
    let c = &*CO.add(k); let m = &*(c.tab as *const Wide);
    if !m.tb { for j in 0..c.nn { let n = g!(LND, c.nd0 + j); let p = g!(POS, n); t!(n) = (*(m.t.as_ptr() as *const u32).add(p as usize >> 5) >> (p & 31) & 1) as u8; } } check1(k);
}
#[cfg(check)] unsafe fn check1(k: usize) {
    let (i, c) = (&*IS.add(k), &*CO.add(k));
    for j in 0..c.ni { let x = g!(LIN, c.in0 + j); let b = g!(INB, c.in0 + j) as usize; if b < 128 { if (i.s[b >> 6] >> (b & 63) & 1) as u32 != value(x) as u32 { BADC += 1; } } }
    for j in 0..c.nn {
        let n = g!(LND, c.nd0 + j); let o = bit(AB2.as_ptr(), c.ni + j); let x = &*ND.add(n as usize); let v = value(n) as u32;
        if x.fl & GATED != 0 && (v != o) != (x.fl & PEND != 0) || x.fl & GATED == 0 && v != o || tn!(n) as u32 != o { BADC += 1; }
    }
}
#[cfg(check)] unsafe fn check() {
    if !CHECKING { return; }
    for k in 0..NI {
        let (i, c) = (&*IS.add(k), &*CO.add(k)); if i.care != 0 { continue; } check0(k);
        for j in 0..c.nn { let x = g!(LND, c.nd0 + j); if tn!(x) as u32 != bit(AB2.as_ptr(), c.ni + j) { BADS += 1; } }
    }
}

// ------------------------------------------------------------------------------------------------ the handheld around the chip
/// nets: 0 oscillator, 1 reset pad, 2-3 pads R3 R4 (high = this row of buttons is selected), 4-7 pads K1-K4, 8-11 control lines of H1 / H2
/// (0 at 8: H1 at the supply, 0 at 9: H1 at ground, both 1: middle level; 10, 11 the same for H2), 12 gate of the piezo key, 13-14 clocks S and R, 15-50 segment pads
static mut IO: [u32; 51] = [0; 51]; static mut ROWS: [u32; 2] = [0; 2]; static mut KV: u32 = 0; static mut QTR: u32 = 0; static mut BAD: u32 = 0;
static mut LON: [u32; 72] = [0; 72]; static mut LTOT: [u32; 72] = [0; 72]; static mut SND: [u8; 65536] = [0; 65536]; static mut SNDN: u32 = 0; static mut CYC: f64 = 0.0;
static mut AWAKE: f64 = 0.0;
#[no_mangle] pub unsafe extern "C" fn io() -> *mut u32 { IO.as_mut_ptr() }
#[no_mangle] pub unsafe extern "C" fn lcd_on() -> *mut u32 { LON.as_mut_ptr() }
#[no_mangle] pub unsafe extern "C" fn lcd_total() -> *mut u32 { LTOT.as_mut_ptr() }
#[no_mangle] pub unsafe extern "C" fn sound() -> *const u8 { SND.as_ptr() }
#[no_mangle] pub unsafe extern "C" fn sound_n() -> u32 { SNDN }
#[no_mangle] pub unsafe extern "C" fn cycles() -> f64 { CYC }
#[no_mangle] pub unsafe extern "C" fn awake() -> f64 { AWAKE }
#[no_mangle] pub unsafe extern "C" fn unsettled() -> u32 { BAD }
#[no_mangle] pub unsafe extern "C" fn quarter_no() -> u32 { QTR }
#[no_mangle] pub unsafe extern "C" fn rows(r3: u32, r4: u32) { ROWS = [r3, r4]; }
#[no_mangle] pub unsafe extern "C" fn phase(q: u32) { QTR = q; }
#[inline(always)] unsafe fn level(i: usize) -> u8 { value(IO[i]) }
unsafe fn buttons() {
    let mut v = 0; for i in 0..2 { if ROWS[i] != 0 && level(2 + i) == 1 { v |= ROWS[i]; } } if v != KV { KV = v; for i in 0..4 { drive(IO[4 + i], (v >> i & 1) as i32); } }
}
/// begins the next quarter of a machine cycle: the oscillator input flips (then call settle)
#[no_mangle] pub unsafe extern "C" fn tick() { buttons(); drive(IO[0], 1 - (QTR & 1) as i32); }
#[no_mangle]
// the end of a quarter
pub unsafe extern "C" fn tock() {
    QTR += 1; if QTR < 4 { return; } QTR = 0; CYC += 1.0; if !(level(13) == 1 && level(14) == 1) { AWAKE += 1.0; }
    // the pads change slowly: every fourth cycle is enough for the glass
    SND[(SNDN & 65535) as usize] = level(12); SNDN = SNDN.wrapping_add(1); if SNDN & 3 != 0 { return; }
    for h in 0..2 {
        let (a, b) = (level(8 + 2 * h), level(9 + 2 * h)); if a == 1 && b == 1 { continue; } let high = (a == 0) as u8;
        for s in 0..36 { LTOT[h * 36 + s] += 1; LON[h * 36 + s] += (level(15 + s) != high) as u32; }
    }
}
/// the probe for the live check: which nets to note (0-4: the four upper stages of the divider and the flag of the second, noted after every quarter;
/// 5-36: noted after the fourth quarter) and what they were (0-3: after every quarter, 4: at the end of the cycle)
static mut PRB: [u32; 37] = [0; 37]; static mut POUT: [u32; 5] = [0; 5];
#[no_mangle] pub unsafe extern "C" fn probe_nets() -> *mut u32 { PRB.as_mut_ptr() }
#[no_mangle] pub unsafe extern "C" fn probe_out() -> *const u32 { POUT.as_ptr() }
#[no_mangle]
pub unsafe extern "C" fn step_quarter() -> u32 {
    let q = QTR as usize & 3; tick(); BAD += settle(6000); tock(); let mut v = 0; for i in 0..5 { v |= (value(PRB[i]) as u32) << i; } POUT[q] = v;
    if QTR == 0 { let mut v = 0; for i in 0..32 { v |= (value(PRB[5 + i]) as u32) << i; } POUT[4] = v; } QTR
}
#[no_mangle] pub unsafe extern "C" fn step_cycle() { while step_quarter() != 0 {} }
#[no_mangle]
pub unsafe extern "C" fn run(n: u32) { for _ in 0..n { loop { tick(); BAD += settle(6000); tock(); if QTR == 0 { break; } } } }
