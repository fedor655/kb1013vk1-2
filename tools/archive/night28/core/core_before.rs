//! Switch-level simulator core of the KB1013VK1-2 netlist for the browser (the model of tools/swsim7.c) plus the handheld around the chip: the
//! oscillator, the button matrix on the R / K pads, the LCD glass on the 36 segment pads and H1 / H2, the piezo on R1.
//!
//! The model.  Nodes carry 0/1; a transistor conducts when its gate is 1 (n) or 0 (p).  Nodes joined by conducting transistors take the value of
//! the supplies they reach (a fight is solved as a network of resistors) or keep their charge.  A node with gates on it changes after its own
//! delay, a change that no longer holds by then is dropped; a node without gates follows at once.
//!
//! The idea.  Cut at the supplies, the chip falls apart into about a thousand islands of transistors that talk to each other only through gates.
//! Where the nodes of an island are heading depends only on its inputs and on the present values of its own nodes.  That string of bits is the
//! question; the answer is computed once by walking through the conducting transistors and then remembered.  A program runs in loops, so nearly
//! every question has been asked before.
//!
//! Build: rustc --edition 2021 --target wasm32-unknown-unknown -C opt-level=3 -C panic=abort -C lto=fat -C target-feature=+simd128,+bulk-memory
//!        --crate-type cdylib -o ../core.wasm core.rs
#![no_std]
#![allow(static_mut_refs, clippy::missing_safety_doc)]
use core::arch::wasm32 as w;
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

#[derive(Clone, Copy)] #[repr(C)] struct Tr { g: u32, a: u32, b: u32, c: f32, ty: u32 }
/// a net: w, sh = the word and the bit that hold its value in the string of its own island; us, cnt = its uses as an input
#[derive(Clone, Copy)] #[repr(C)] struct Node { w: *mut u64, sh: u8, val: u8, drv: i8, pend: i8, isl: u16, dly: u16, us: u32, cnt: u16, hasg: u16, evst: u32, due: u32, tog: u32 }
/// an island: ni inputs, nn nodes; its state is the string of input values (bits 0..ni) and node values (bits ni..ni+nn).  s = the string, t = the
/// values the nodes are going to, g = nodes with gates, m = nodes without gates.  kind 0: up to 14 bits, tab = answers at the number s;
/// kind 1: up to 63 bits, tab = rows of two (question, answer); kind 2..: that many words, and s, t, g, m are the addresses of the strings
#[derive(Clone, Copy)] #[repr(C)] struct Isl { s: u64, t: u64, g: u64, m: u64, tab: *mut u64, mask: u32, kind: u8, queued: u8, ni: u16, due: i32, nd: *mut u32, fresh: u32, limit: u32, bits: u32 }
#[derive(Clone, Copy)] #[repr(C)] struct Cold { nn: u32, nd0: u32, tr0: u32, ntr: u32, gs0: u32, in0: u32 }
#[derive(Clone, Copy)] #[repr(C)] struct Use { w: *mut u64, k: u32 }     // k = island << 6 | bit
#[derive(Clone, Copy)] #[repr(C)] struct Ev { next: i32, st: u32, g: u32, nv: u32 }
const WHEEL: usize = 1024; const EVMAX: usize = 262144; const NO: u32 = u32::MAX; const NOI: u16 = u16::MAX; const SMALL: u32 = 14; const KNOWN: u16 = 0x8000;
st!(TRS: Tr, ND: Node, IS: Isl, CO: Cold, USE: Use, CAP: f32, VAL: u8, TOG: u32, LND: u32, LTR: u32, GS: u32, TA: u16, TB: u16, QUEUE: u16, QCOPY: u16, EVB: Ev, WH: i32, RA: u32, RB: u32, RM: u64,
    CUT: u8, W_ST: u32, W_GR: u32, W_IX: u32, W_CS: u32, W_CE: u32, W_ON: u32, W_SEEN: u8, W_V: f64, AMAT: f64);
static mut N: usize = 0; static mut NT: usize = 0; static mut NR: usize = 0; static mut NI: usize = 0; static mut BUILT: bool = false; static mut RWL: [i32; 64] = [-1; 64]; static mut RC: f32 = 0.1; static mut NQ: usize = 0; static mut GID: u32 = 1;
static mut EVFREE: i32 = -1; static mut EVUSED: usize = 0; static mut NPEND: i32 = 0; static mut NOW: u32 = 0; static mut ASKED: f64 = 0.0; static mut DONE: f64 = 0.0; static mut QUIET: bool = false; static mut AMAX: usize = 0; static mut MAXBITS: u32 = 16; static mut CUTS: u32 = 0; static mut ANS: [u64; 64] = [0; 64];

#[no_mangle]
pub unsafe extern "C" fn init(n: usize, nt: usize, ty: *const u8, ga: *const u32, a: *const u32, b: *const u32, c: *const f32, cap: *const f32, dly: *const u32) {
    N = n; NT = nt; TRS = arr(nt + 7000); CUT = arr(nt + 7000); ND = arr(n); CAP = arr(n); VAL = arr(n); TOG = arr(n); EVB = arr(EVMAX); WH = arr(WHEEL);
    for i in 0..n { let x = &mut *ND.add(i); x.drv = -1; x.pend = -1; x.isl = NOI; x.dly = (*dly.add(i)).clamp(1, WHEEL as u32 - 1) as u16; g!(CAP, i) = *cap.add(i); }
    for i in 0..nt { g!(TRS, i) = Tr { g: *ga.add(i), a: *a.add(i), b: *b.add(i), c: *c.add(i), ty: *ty.add(i) as u32 }; (*ND.add(*ga.add(i) as usize)).hasg = 1; }
    for i in 0..WHEEL { g!(WH, i) = -1; }
}
/// the ROM cells: pairs of neighbouring strips with the mask of the word lines that have a p transistor between them
#[no_mangle]
pub unsafe extern "C" fn rom(np: usize, a: *const u32, b: *const u32, lo: *const u32, hi: *const u32, wl: *const i32, c: f32) {
    NR = np; RC = c; RA = arr(np); RB = arr(np); RM = arr(np);
    for i in 0..np { g!(RA, i) = *a.add(i); g!(RB, i) = *b.add(i); g!(RM, i) = *lo.add(i) as u64 | (*hi.add(i) as u64) << 32; }
    for i in 0..64 { RWL[i] = *wl.add(i); if RWL[i] >= 0 { (*ND.add(RWL[i] as usize)).hasg = 1; } }
}
#[no_mangle] pub unsafe extern "C" fn max_bits(b: u32) { MAXBITS = b; }
#[inline(always)] unsafe fn push(k: u32) { let i = IS.add(k as usize); if (*i).queued == 0 { (*i).queued = 1; g!(QUEUE, NQ) = k as u16; NQ += 1; } }
#[inline(always)] unsafe fn value(n: u32) -> u8 { let x = &*ND.add(n as usize); if x.isl != NOI { (*x.w >> x.sh & 1) as u8 } else { x.val } }
#[inline(always)] unsafe fn bit(p: *const u64, x: u32) -> u32 { (g!(p, x >> 6) >> (x & 63) & 1) as u32 }
#[inline(always)] unsafe fn flip(p: *mut u64, x: u32) { g!(p, x >> 6) ^= 1 << (x & 63); }
#[inline(always)] fn mix(h: u64) -> u64 { let h = (h ^ h >> 32).wrapping_mul(0x9E3779B97F4A7C15); h ^ h >> 29 }
#[inline(always)] unsafe fn hash(s: *const u64, kw: usize) -> u64 { let mut h = 0u64; for k in 0..kw { h = (h ^ g!(s, k)).wrapping_mul(0x9E3779B97F4A7C15); h ^= h >> 31; } h }
unsafe fn find(p: *mut u32, mut a: u32) -> u32 { while g!(p, a) != a { g!(p, a) = g!(p, g!(p, a)); a = g!(p, a); } a }

unsafe fn load_state() {                                                 // values of all nets -> strings; everything is to be looked at again
    for k in 0..NI { let i = &mut *IS.add(k); i.due = 0; if i.kind < 2 { i.s = 0; i.t = 0; } else { for j in 0..i.kind { g!(i.s as usize as *mut u64, j) = 0; g!(i.t as usize as *mut u64, j) = 0; } } }
    for n in 0..N { let x = &*ND.add(n); if x.val != 0 {
        if x.isl != NOI { let i = &mut *IS.add(x.isl as usize); *x.w ^= 1 << x.sh; if i.kind < 2 { i.t ^= 1 << x.sh; } else { let wd = (x.w as usize - i.s as usize) / 8; g!(i.t as usize as *mut u64, wd) ^= 1 << x.sh; } }
        for k in x.us..x.us + x.cnt as u32 { let u = &*USE.add(k as usize); *u.w ^= 1 << (u.k & 63); } } }
    for k in 0..NI as u32 { push(k); }
}
/// cuts the chip into islands; called once, after all supplies and inputs have been driven
unsafe fn build() {
    let (n, total) = (N, { let mut t = NT; for i in 0..NR { t += g!(RM, i).count_ones() as usize; } t }); let mut nrc = NT;
    for i in 0..NR { for j in 0..64 { if g!(RM, i) >> j & 1 == 1 { g!(TRS, nrc) = Tr { g: RWL[j] as u32, a: g!(RA, i), b: g!(RB, i), c: RC, ty: 0 }; nrc += 1; } } }
    let p: *mut u32 = arr(n); for i in 0..n { g!(p, i) = i as u32; }
    let free = |x: u32| (*ND.add(x as usize)).drv < 0; let hasg = |x: u32| (*ND.add(x as usize)).hasg != 0;
    for i in 0..total { let t = g!(TRS, i); if free(t.a) && free(t.b) { let (x, y) = (find(p, t.a), find(p, t.b)); g!(p, x) = y; } }
    let (own, cnt, used, num, bt): (*mut u32, *mut u32, *mut u8, *mut u32, *mut u32) = (arr(total), arr(n), arr(n), arr(n), arr(n));
    for i in 0..total { let t = g!(TRS, i); let o = if free(t.a) { find(p, t.a) } else if free(t.b) { find(p, t.b) } else { NO }; g!(own, i) = o; if o != NO { g!(used, t.a) = 1; g!(used, t.b) = 1; g!(cnt, o) += 1; } }
    NI = 0; for i in 0..n as u32 { g!(num, i) = NO; if free(i) && g!(used, i) != 0 && find(p, i) == i && g!(cnt, i) != 0 { g!(num, i) = NI as u32; NI += 1; } }
    IS = arr(NI); CO = arr(NI); LND = arr(n); LTR = arr(total); TA = arr(total); TB = arr(total); QUEUE = arr(NI); QCOPY = arr(NI); GS = arr(4 * total + 2 * NI); let lin: *mut u32 = arr(2 * total);
    for i in 0..n as u32 { if free(i) && g!(used, i) != 0 { let k = g!(num, find(p, i)); (*ND.add(i as usize)).isl = k as u16; (*CO.add(k as usize)).nn += 1; } }
    let mut q = 0; for k in 0..NI { let i = &mut *CO.add(k); i.nd0 = q; q += i.nn; i.nn = 0; }
    for x in 0..n as u32 { let nd = &*ND.add(x as usize); if nd.isl != NOI { let i = &mut *CO.add(nd.isl as usize); g!(bt, x) = i.nn; g!(LND, i.nd0 + i.nn) = x; i.nn += 1; } }
    for i in 0..total { if g!(own, i) != NO { (*CO.add(g!(num, g!(own, i)) as usize)).ntr += 1; } }
    q = 0; for k in 0..NI { let i = &mut *CO.add(k); i.tr0 = q; q += i.ntr; i.ntr = 0; }
    for x in 0..total { if g!(own, x) != NO { let i = &mut *CO.add(g!(num, g!(own, x)) as usize); g!(LTR, i.tr0 + i.ntr) = x as u32; i.ntr += 1; } }
    let (mark, mb, uc): (*mut u32, *mut u32, *mut u32) = (arr(n), arr(n), arr(n + 1)); for i in 0..n { g!(mark, i) = NO; } let (mut at, mut ng, mut mt, mut mn) = (0u32, 0u32, 0u32, 0u32); let (key, ord): (*mut u32, *mut u32) = (arr(total), arr(total));
    for k in 0..NI {
        let (i, c) = (&mut *IS.add(k), &mut *CO.add(k)); c.in0 = at; let mut ni = 0;
        let inp = |x: u32, ni: &mut u32| -> u32 { if g!(mark, x) != k as u32 { g!(mark, x) = k as u32; g!(mb, x) = *ni; g!(lin, at + *ni) = x; *ni += 1; g!(uc, x + 1) += 1; } g!(mb, x) };
        for j in 0..c.ntr { let t = g!(TRS, g!(LTR, c.tr0 + j)); g!(key, j) = inp(t.g, &mut ni) << 1 | t.ty; for x in [t.a, t.b] { if !free(x) && hasg(x) { inp(x, &mut ni); } } }
        // the transistors in the order of their gates (a counting sort), so that a look walks through the conducting ones only
        let gs = GS.add(ng as usize); c.gs0 = ng; for j in 0..c.ntr { g!(gs, g!(key, j) + 1) += 1; } for j in 0..2 * ni { g!(gs, j + 1) += g!(gs, j); } for j in 0..c.ntr { g!(ord, g!(gs, g!(key, j))) = g!(LTR, c.tr0 + j); g!(gs, g!(key, j)) += 1; } for j in (0..2 * ni).rev() { g!(gs, j + 1) = g!(gs, j); } g!(gs, 0) = 0; ng += 2 * ni + 2;
        for j in 0..c.ntr { let t = g!(TRS, g!(ord, j)); g!(LTR, c.tr0 + j) = g!(ord, j); for e in 0..2 { let x = if e == 0 { t.a } else { t.b }; let v = if free(x) { g!(bt, x) } else if !hasg(x) { if (*ND.add(x as usize)).drv != 0 { 0xffff } else { 0xfffe } } else { 0x8000 | inp(x, &mut ni) }; if e == 0 { g!(TA, c.tr0 + j) = v as u16 } else { g!(TB, c.tr0 + j) = v as u16 } } }
        at += ni; let nb = ni + c.nn; let kw = if nb <= 63 { 1 } else { (nb + 63) / 64 }; i.ni = ni as u16; i.kind = if nb <= SMALL { 0 } else { kw as u8 }; i.nd = LND.wrapping_add(c.nd0 as usize).wrapping_sub(ni as usize); mt = mt.max(c.ntr); mn = mn.max(c.nn);
        if i.kind < 2 { for j in 0..c.nn { if hasg(g!(LND, c.nd0 + j)) { i.g |= 1 << (ni + j) } else { i.m |= 1 << (ni + j) } } }
        else { let (a, b, g, m): (*mut u64, *mut u64, *mut u64, *mut u64) = (arr(kw as usize), arr(kw as usize), arr(kw as usize), arr(kw as usize)); for j in 0..c.nn { flip(if hasg(g!(LND, c.nd0 + j)) { g } else { m }, ni + j); } i.s = a as u64; i.t = b as u64; i.g = g as u64; i.m = m as u64; }
        if i.kind == 0 { i.bits = nb; i.tab = arr::<u16>(1 << nb) as *mut u64; } else { i.bits = if ni <= 4 { 5 } else { 7 }; let z = (2 * kw as usize) << i.bits; i.tab = arr(z); core::ptr::write_bytes(i.tab, 0xff, z); }
        i.mask = (1 << i.bits) - 1; i.limit = 1 << i.bits;
        for j in 0..c.nn { let x = &mut *ND.add(g!(LND, c.nd0 + j) as usize); let b = ni + j; x.sh = (b & 63) as u8; x.w = if i.kind < 2 { &mut i.s } else { (i.s as usize as *mut u64).add((b >> 6) as usize) }; }
    }
    USE = arr(at as usize); let mut q = 0; for i in 0..n { let x = &mut *ND.add(i); x.us = q; x.cnt = g!(uc, i + 1) as u16; q += x.cnt as u32; g!(uc, i + 1) = 0; }
    for k in 0..NI { let (i, c) = (&mut *IS.add(k), &*CO.add(k)); for j in 0..i.ni as u32 { let x = g!(lin, c.in0 + j); let u = (*ND.add(x as usize)).us + g!(uc, x + 1); g!(uc, x + 1) += 1; g!(USE, u) = Use { w: if i.kind < 2 { &mut i.s } else { (i.s as usize as *mut u64).add((j >> 6) as usize) }, k: (k as u32) << 6 | (j & 63) }; } }
    W_ST = arr(mn as usize); W_GR = arr(mn as usize); W_IX = arr(mn as usize); W_CS = arr(mn as usize + 1); W_CE = arr(2 * mt as usize); W_ON = arr(mt as usize); W_SEEN = arr(mn as usize); W_V = arr(mn as usize); BUILT = true; load_state();
}
/// the answer to a question that has not been asked before: walk through the conducting transistors of the island
#[inline(never)]
unsafe fn compute(k: usize, s: *const u64, out: *mut u64) {
    let (i, co) = (&*IS.add(k), &*CO.add(k)); let (n, ni) = (co.nn, i.ni as u32); let (a, b, gs, cs, ce, ix, seen, gr) = (TA.add(co.tr0 as usize), TB.add(co.tr0 as usize), GS.add(co.gs0 as usize), W_CS, W_CE, W_IX, W_SEEN, W_GR); let mut m = 0u32; DONE += 1.0;
    core::ptr::write_bytes(cs, 0, n as usize + 2); core::ptr::write_bytes(seen, 0, n as usize); core::ptr::write_bytes(out, 0, (i.kind as usize).max(1));
    for x in 0..ni { let q = 2 * x + bit(s, x); for j in g!(gs, q)..g!(gs, q + 1) { if CUTS != 0 && g!(CUT, g!(LTR, co.tr0 + j)) != 0 { continue; } g!(W_ON, m) = j; m += 1; let (l, r) = (g!(a, j) as u32, g!(b, j) as u32); if l < 0x8000 { g!(cs, l + 1) += 1; } if r < 0x8000 { g!(cs, r + 1) += 1; } } }
    if CUTS != 0 { for j in 0..co.ntr { if g!(CUT, g!(LTR, co.tr0 + j)) == 2 { g!(W_ON, m) = j; m += 1; let (l, r) = (g!(a, j) as u32, g!(b, j) as u32); if l < 0x8000 { g!(cs, l + 1) += 1; } if r < 0x8000 { g!(cs, r + 1) += 1; } } } }
    for x in 0..n { g!(cs, x + 1) += g!(cs, x); g!(ix, x) = g!(cs, x); }
    for x in 0..m { let j = g!(W_ON, x); for v in [g!(a, j), g!(b, j)] { if v < 0x8000 { g!(ce, g!(ix, v)) = j; g!(ix, v) += 1; } } }
    let far = |e: u32, x: u32| -> u32 { if g!(a, e) as u32 == x { g!(b, e) as u32 } else { g!(a, e) as u32 } };
    let level = |o: u32| -> bool { o == 0xffff || (o < 0xfffe && bit(s, o & 0x7fff) == 1) };
    for f in 0..n {
        if g!(seen, f) != 0 { continue; }
        let (mut c, mut sp, mut d0, mut d1) = (0u32, 1u32, false, false); g!(W_ST, 0) = f; g!(seen, f) = 1;
        while sp > 0 { sp -= 1; let x = g!(W_ST, sp); g!(gr, c) = x; c += 1; for k in g!(cs, x)..g!(cs, x + 1) { let o = far(g!(ce, k), x); if o >= 0x8000 { if level(o) { d1 = true } else { d0 = true } } else if g!(seen, o) == 0 { g!(seen, o) = 1; g!(W_ST, sp) = o; sp += 1; } } }
        if d0 && d1 {
            let (z, wd) = (c as usize, c as usize + 1); if AMAX < z { AMAX = z; AMAT = arr(z * wd); } let m = AMAT; core::ptr::write_bytes(m, 0, z * wd); for j in 0..c { g!(ix, g!(gr, j)) = j; }
            for j in 0..z { let x = g!(gr, j); let r = m.add(j * wd); for k in g!(cs, x)..g!(cs, x + 1) { let e = g!(ce, k); let o = far(e, x); let q = g!(TRS, g!(LTR, co.tr0 + e)).c as f64; if o == x { continue; } g!(r, j) += q; if o >= 0x8000 { if level(o) { g!(r, z) += q; } } else { g!(r, g!(ix, o)) -= q; } } if g!(r, j) == 0.0 { g!(r, j) = 1e-9; } }
            for j in 0..z { let p = g!(m, j * wd + j); if p.abs() < 1e-12 { continue; } for r in j + 1..z { let f = g!(m, r * wd + j) / p; if f == 0.0 { continue; } for k in j..=z { g!(m, r * wd + k) -= f * g!(m, j * wd + k); } } }
            for j in (0..z).rev() { let mut v = g!(m, j * wd + z); for k in j + 1..z { v -= g!(m, j * wd + k) * g!(W_V, k); } let p = g!(m, j * wd + j); g!(W_V, j) = if p.abs() < 1e-12 { 0.5 } else { v / p }; }
            for j in 0..c { if g!(W_V, j) > 0.5 { flip(out, ni + g!(gr, j)); } } continue;
        }
        let v = if d0 || d1 { d1 } else { let (mut c0, mut c1) = (0f32, 0f32); for j in 0..c { let x = g!(gr, j); let q = g!(CAP, g!(LND, co.nd0 + x)); if bit(s, ni + x) == 1 { c1 += q } else { c0 += q } } c1 > c0 };
        if v { for j in 0..c { flip(out, ni + g!(gr, j)); } }
    }
}
#[inline(always)] unsafe fn put(i: &Isl, key: *const u64, ans: *const u64) {              // the newest answer stands first in its row of two
    let kw = i.kind as usize; let e = i.tab.add(2 * kw * ((mix(if kw == 1 { *key } else { hash(key, kw) }) >> 7) as u32 & i.mask & !1) as usize); core::ptr::copy_nonoverlapping(e, e.add(2 * kw), 2 * kw); core::ptr::copy_nonoverlapping(key, e, kw); core::ptr::copy_nonoverlapping(ans, e.add(kw), kw);
}
#[inline(never)] unsafe fn learn(k: usize, key: *const u64, ans: *mut u64) {             // computes, remembers; an island with many different questions gets a longer table
    compute(k, key, ans); let i = &mut *IS.add(k); i.fresh += 1; if i.fresh > i.limit {
        let kw = i.kind as usize; let lim = if kw == 1 { MAXBITS } else if (*CO.add(k)).ntr > 5000 { MAXBITS } else if kw < 4 { MAXBITS - 1 } else { MAXBITS - 2 };
        if i.bits >= lim { i.limit = u32::MAX; } else { let (old, z) = (i.tab, 1usize << i.bits); i.bits = (i.bits + 2).min(lim); i.mask = (1 << i.bits) - 1; i.limit = 1 << i.bits; i.fresh = 0; let q = (2 * kw) << i.bits; i.tab = arr(q); core::ptr::write_bytes(i.tab, 0xff, q); for j in (0..z).rev() { let e = old.add(2 * kw * j); if g!(e, kw - 1) != u64::MAX { put(i, e, e.add(kw)); } } }
    }
    put(i, key, ans);
}
#[inline(always)]
unsafe fn schedule(is: *mut Isl, n: u32, v: u32, is_cur: bool) {         // the node is going to v from now on; is_cur: that is what it has already
    let x = &mut *ND.add(n as usize); if x.pend >= 0 { x.pend = -1; x.evst += 1; NPEND -= 1; if x.due == NOW { (*is.add(x.isl as usize)).due -= 1; } }
    if is_cur { return; }
    let e = if EVFREE >= 0 { let e = EVFREE; EVFREE = g!(EVB, e).next; e } else { if EVUSED >= EVMAX { w::unreachable() } EVUSED += 1; EVUSED as i32 - 1 };
    let at = NOW.wrapping_add(x.dly as u32); let slot = at as usize & (WHEEL - 1); x.evst += 1; g!(EVB, e) = Ev { next: g!(WH, slot), st: x.evst, g: GID, nv: n << 1 | v }; g!(WH, slot) = e; x.pend = v as i8; NPEND += 1; x.due = at;
}
unsafe fn quiet_count(nd: *const u32, mut q: u64) { while q != 0 { let b = q.trailing_zeros(); q &= q - 1; (*ND.add(g!(nd, b) as usize)).tog += 1; } }
/// looks at the queued islands; part: in the middle of a moment, only those whose own nodes still have a change due at this very moment (the look may
/// cancel it: the first of two simultaneous changes wins, as in a latch), the rest wait until the moment is over
unsafe fn evaluate(part: bool) {
    let (is, cnt, q) = (IS, NQ, QCOPY); core::ptr::copy_nonoverlapping(QUEUE, q, cnt); NQ = 0; let mut asked = 0;
    for x in 0..cnt {
        let k = g!(q, x) as usize; let i = &mut *is.add(k); if part && i.due == 0 { g!(QUEUE, NQ) = k as u16; NQ += 1; continue; }
        i.queued = 0; GID = GID.wrapping_add(1); asked += 1; let nd = i.nd;
        if i.kind < 2 {
            let s = i.s; let mut o;
            if i.kind == 0 { let d = (i.tab as *mut u16).add(s as usize); if *d & KNOWN == 0 { o = 0; compute(k, &s, &mut o); *d = o as u16 | KNOWN; } o = (*d & (KNOWN - 1)) as u64; }
            else { let e = i.tab.add(((mix(s) >> 7) as u32 & i.mask & !1) as usize * 2); if g!(e, 0) == s { o = g!(e, 1); } else if g!(e, 2) == s { o = g!(e, 3); } else { o = 0; learn(k, &s, &mut o); } }
            let (mut dg, dq) = ((o ^ i.t) & i.g, (o ^ s) & i.m); if QUIET && dq != 0 { quiet_count(nd, dq); }
            i.s = s ^ dq; i.t = o; while dg != 0 { let b = dg.trailing_zeros(); dg &= dg - 1; schedule(is, g!(nd, b), (o >> b & 1) as u32, (o ^ s) >> b & 1 == 0); }
        } else {
            let kw = i.kind as usize; let (s, t, g, m) = (i.s as usize as *mut u64, i.t as usize as *mut u64, i.g as usize as *const u64, i.m as usize as *const u64); let e = i.tab.add(2 * kw * ((mix(hash(s, kw)) >> 7) as u32 & i.mask & !1) as usize);
            let same = |e: *const u64| { let mut d = 0; for k in 0..kw { d |= g!(e, k) ^ g!(s, k); } d == 0 };
            let o: *const u64 = if same(e) { e.add(kw) } else if same(e.add(2 * kw)) { e.add(3 * kw) } else { learn(k, s, ANS.as_mut_ptr()); ANS.as_ptr() };
            for k in 0..kw { let (ok, c0) = (g!(o, k), g!(s, k)); let (mut dg, dq) = ((ok ^ g!(t, k)) & g!(g, k), (ok ^ c0) & g!(m, k)); if QUIET && dq != 0 { quiet_count(nd.add(k * 64), dq); } g!(s, k) = c0 ^ dq; g!(t, k) = ok; while dg != 0 { let b = dg.trailing_zeros(); dg &= dg - 1; schedule(is, g!(nd, (k as u32) * 64 + b), (ok >> b & 1) as u32, (ok ^ c0) >> b & 1 == 0); } }
        }
    }
    ASKED += asked as f64;
}
#[inline(always)]
unsafe fn set_val(x: &mut Node, v: u8) { x.val = v; x.tog += 1; if x.isl != NOI { *x.w ^= 1 << x.sh; } let u = USE.add(x.us as usize); for k in 0..x.cnt as usize { let q = &*u.add(k); *q.w ^= 1 << (q.k & 63); push(q.k >> 6); } }
/// drives an input or a supply; before the first settle this also declares it as driven
#[no_mangle]
pub unsafe extern "C" fn drive(n: u32, v: i32) { let x = &mut *ND.add(n as usize); x.drv = v as i8; if x.val as i32 == v { return; } if !BUILT { x.val = v as u8; return; } set_val(x, v as u8); }
/// runs until nothing is pending; 1 if that took longer than max time units
#[no_mangle]
pub unsafe extern "C" fn settle(max: u32) -> u32 {
    if !BUILT { build(); } let t0 = NOW; let (wh, evb, nds, is) = (WH, EVB, ND, IS);
    loop {
        if NQ != 0 { evaluate(false); }
        if NPEND == 0 { return 0; }
        let mut slot; let mut e; loop { if NOW.wrapping_sub(t0) >= max { return 1; } NOW = NOW.wrapping_add(1); slot = NOW as usize & (WHEEL - 1); e = g!(wh, slot); if e >= 0 { break; } }
        g!(wh, slot) = -1;
        if g!(evb, e).next < 0 {                                         // a single change at this moment
            let v = g!(evb, e); let x = &mut *nds.add((v.nv >> 1) as usize); if v.st == x.evst && x.pend >= 0 { x.pend = -1; NPEND -= 1; set_val(x, (v.nv & 1) as u8); } g!(evb, e).next = EVFREE; EVFREE = e; continue;
        }
        let mut y = e; while y >= 0 { let v = &*evb.add(y as usize); let x = &*nds.add((v.nv >> 1) as usize); if v.st == x.evst && x.isl != NOI { (*is.add(x.isl as usize)).due += 1; } y = v.next; }
        while e >= 0 {
            let v = g!(evb, e); let x = &mut *nds.add((v.nv >> 1) as usize); if v.st == x.evst && x.pend >= 0 { x.pend = -1; NPEND -= 1; if x.isl != NOI { (*is.add(x.isl as usize)).due -= 1; } set_val(x, (v.nv & 1) as u8); }
            g!(evb, e).next = EVFREE; EVFREE = e; e = v.next; if NQ != 0 && e >= 0 && g!(evb, e).g != v.g { evaluate(true); }
        }
    }
}
/// brings the values and the counts of changes of all nets into two plain arrays and returns the first one
#[no_mangle] pub unsafe extern "C" fn vals() -> *const u8 { for n in 0..N as u32 { g!(VAL, n) = value(n); g!(TOG, n) = (*ND.add(n as usize)).tog; } VAL }
#[no_mangle] pub unsafe extern "C" fn get(n: u32) -> u32 { value(n) as u32 }
#[no_mangle] pub unsafe extern "C" fn toggles() -> *mut u32 { TOG }
/// takes the values of all nets from the array of vals()
#[no_mangle] pub unsafe extern "C" fn set_all() { for n in 0..N { let x = &mut *ND.add(n); if x.pend >= 0 { x.pend = -1; x.evst += 1; NPEND -= 1; } x.val = if x.drv >= 0 { x.drv as u8 } else { g!(VAL, n) }; } load_state(); }
#[no_mangle] pub unsafe extern "C" fn count_quiet(v: u32) { QUIET = v != 0; }
/// breaks a transistor of the running chip: 0 = whole again, 1 = taken out (never conducts), 2 = burnt through (always conducts); its island forgets its answers
#[no_mangle]
pub unsafe extern "C" fn cut(t: u32, mode: u32) {
    let old = g!(CUT, t); if old as u32 == mode { return; } g!(CUT, t) = mode as u8; if old == 0 { CUTS += 1; } else if mode == 0 { CUTS -= 1; }
    for k in 0..NI { let c = &*CO.add(k); for j in 0..c.ntr { if g!(LTR, c.tr0 + j) == t {
        let i = &mut *IS.add(k); if i.kind == 0 { core::ptr::write_bytes(i.tab as *mut u16, 0, 1 << i.bits); } else { core::ptr::write_bytes(i.tab, 0xff, (2 * i.kind as usize) << i.bits); } i.fresh = 0; push(k as u32); return;
    } } }
}
#[no_mangle] pub unsafe extern "C" fn cuts() -> u32 { CUTS }
#[no_mangle] pub unsafe extern "C" fn asked() -> f64 { ASKED }
#[no_mangle] pub unsafe extern "C" fn computed() -> f64 { DONE }

// ------------------------------------------------------------------------------------------------ the handheld around the chip
/// nets: 0 oscillator, 1 reset pad, 2-3 pads R3 R4 (high = this row of buttons is selected), 4-7 pads K1-K4, 8-11 control lines of H1 / H2
/// (0 at 8: H1 at the supply, 0 at 9: H1 at ground, both 1: middle level; 10, 11 the same for H2), 12 gate of the piezo key, 13-14 clocks S and R, 15-50 segment pads
static mut IO: [u32; 51] = [0; 51]; static mut ROWS: [u32; 2] = [0; 2]; static mut KV: u32 = 0; static mut QTR: u32 = 0; static mut BAD: u32 = 0;
static mut LON: [u32; 72] = [0; 72]; static mut LTOT: [u32; 72] = [0; 72]; static mut SND: [u8; 65536] = [0; 65536]; static mut SNDN: u32 = 0; static mut CYC: f64 = 0.0; static mut AWAKE: f64 = 0.0;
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
unsafe fn buttons() { let mut v = 0; for i in 0..2 { if ROWS[i] != 0 && level(2 + i) == 1 { v |= ROWS[i]; } } if v != KV { KV = v; for i in 0..4 { drive(IO[4 + i], (v >> i & 1) as i32); } } }
/// begins the next quarter of a machine cycle: the oscillator input flips (then call settle)
#[no_mangle] pub unsafe extern "C" fn tick() { buttons(); drive(IO[0], 1 - (QTR & 1) as i32); }
#[no_mangle]
pub unsafe extern "C" fn tock() {                                       // the end of a quarter
    QTR += 1; if QTR < 4 { return; }
    QTR = 0; CYC += 1.0; if !(level(13) == 1 && level(14) == 1) { AWAKE += 1.0; }
    SND[(SNDN & 65535) as usize] = level(12); SNDN = SNDN.wrapping_add(1); if SNDN & 3 != 0 { return; }        // the pads change slowly: every fourth cycle is enough for the glass
    for h in 0..2 { let (a, b) = (level(8 + 2 * h), level(9 + 2 * h)); if a == 1 && b == 1 { continue; } let high = (a == 0) as u8; for s in 0..36 { LTOT[h * 36 + s] += 1; LON[h * 36 + s] += (level(15 + s) != high) as u32; } }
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
