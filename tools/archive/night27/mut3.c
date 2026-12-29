/* mut2.c : takes one transistor at a time out of the chip while it carries out a program of the exam (job.js) and compares it with the healthy chip in every cycle.
   mut2 job list out part parts [limit step skip]      limit > 0: the charge of a wire that nobody drives lasts only so many cycles, looked at every step cycles, nothing is compared in the first skip cycles
   out: transistor, cycle (or -1), what differed first */
#include <stdio.h>
#include <time.h>
static int cut_pos = -1, cut_mode = 0;
#include "swsim7m.c"
static int lk_ = 0, al, be;
/* ---- from leak.c: which wires hang in the air */
static u8 *flt = 0, *drivn = 0; static int *age = 0;
static void groups(Isl *I, const u64 *s, u8 *fl) {          /* marks the nodes of the island that hang in the air right now */
    int i, j, k, n = I->nn, ni = I->ni, m = 0; const u16 *a = ta + I->tr0, *b = tb + I->tr0; const int *gs = gst + I->gs0; memset(w_cs, 0, sizeof(int) * (n + 2)); memset(w_seen, 0, n);
    for (i = 0; i < ni; i++) { int q = 2 * i + BIT(s, i); for (j = gs[q]; j < gs[q + 1]; j++) { if (I->tr0 + j == cut_pos) continue; w_on[m++] = j; if (a[j] < 0x8000) w_cs[a[j] + 1]++; if (b[j] < 0x8000) w_cs[b[j] + 1]++; } }
    for (i = 0; i < n; i++) { w_cs[i + 1] += w_cs[i]; w_idx[i] = w_cs[i]; } for (i = 0; i < m; i++) { j = w_on[i]; if (a[j] < 0x8000) w_ce[w_idx[a[j]]++] = j; if (b[j] < 0x8000) w_ce[w_idx[b[j]]++] = j; }
    for (i = 0; i < n; i++) { if (w_seen[i]) continue; int g = 0, sp = 0, d = 0; w_stack[sp++] = i; w_seen[i] = 1; while (sp) { int x = w_stack[--sp]; w_grp[g++] = x; for (k = w_cs[x]; k < w_cs[x + 1]; k++) { int e = w_ce[k], o = a[e] == x ? b[e] : a[e]; if (o >= 0x8000) d = 1; else if (!w_seen[o]) { w_seen[o] = 1; w_stack[sp++] = o; } } } for (j = 0; j < g; j++) fl[lnd[I->nd0 + w_grp[j]]] = !d; }
}
static int only = -1;                                       /* >= 0: only this island is looked at (the one that lost a transistor: elsewhere the healthy chip has shown that leaking does no harm) */
static void look(void) { if (only >= 0) { Isl *I = &is[only]; groups(I, I->kw <= 1 ? &I->s1 : I->st, flt); for (int j = 0; j < I->nn; j++) { int i = lnd[I->nd0 + j]; if (!flt[i]) drivn[i] = 1; } return; } for (int k = 0; k < NI; k++) { Isl *I = &is[k]; groups(I, I->kw <= 1 ? &I->s1 : I->st, flt); } for (int i = 0; i < N; i++) if (isl_of[i] < 0 || !flt[i]) drivn[i] = 1; }
static void turn(int n) { int v = 1 - sim_get(n); if (pend[n] >= 0) { pend[n] = -1; evst[n]++; npend--; } set_val(n, v); push(isl_of[n]); Isl *I = &is[isl_of[n]]; int b = I->ni + bit_of[n]; if (I->kw <= 1) { if ((I->t1 >> b & 1) != (u64)v) I->t1 ^= 1ull << b; } else if (BIT(I->tgt, b) != v) FLIP(I->tgt, b); }

static void rd(void *p, size_t s, size_t n, FILE *f) { if (fread(p, s, n, f) != n) { fprintf(stderr, "short file\n"); exit(2); } }
static int *ri(size_t n, FILE *f) { int *p = malloc(4 * (n + 1)); rd(p, 4, n, f); return p; } static float *rf(size_t n, FILE *f) { float *p = malloc(4 * (n + 1)); rd(p, 4, n, f); return p; } static u8 *rb(size_t n, FILE *f) { u8 *p = malloc(n + 1); rd(p, 1, n, f); return p; }
static int h[10], *io, *pl, *pg, *pads, *gl, *gw, *ad, nx, cyc_n, gn, test; static u8 *st, *inp, *ext; static float rc;
static void load(const char *fn) {
    FILE *f = fopen(fn, "rb"); rd(h, 4, 10, f); if (h[0] != 0x4a4f4232) exit(3); int n = h[1], nd = h[2], np = h[3], nv = h[4], ns = h[5]; nx = h[6]; cyc_n = h[7]; gn = h[8]; test = h[9]; rd(&rc, 4, 1, f);
    int *ty = ri(nd, f), *g = ri(nd, f), *a = ri(nd, f), *b = ri(nd, f); float *c = rf(nd, f), *cp = rf(n, f); int *dl = ri(n, f), *ra = ri(np, f), *rbb = ri(np, f); u32 *rm = (u32 *)ri(2 * np, f); int *wl = ri(64, f), *vdd = ri(nv, f), *vss = ri(ns, f), *dv = ri(nx, f); io = ri(51, f); pl = ri(6, f); pg = ri(5, f); pads = ri(8, f); gl = ri(gn, f); int tot = 0; for (int i = 0; i < gn; i++) tot += gl[i]; gw = ri(tot, f); st = rb(n, f); inp = rb(cyc_n, f); ext = rb(0x740, f); ad = ri(cyc_n, f); fclose(f);
    sim_init(n, nd, ty, g, a, b, c); u64 *m = malloc(8 * np); for (int i = 0; i < np; i++) m[i] = rm[2 * i] | (u64)rm[2 * i + 1] << 32; sim_rom(np, ra, rbb, m, wl, rc); for (int i = 0; i < n; i++) { sim_set_cap(i, cp[i]); sim_set_delay(i, dl[i]); }
    for (int i = 0; i < nv; i++) sim_drive(vdd[i], 1); for (int i = 0; i < ns; i++) sim_drive(vss[i], 0); for (int i = 0; i < nx; i++) sim_drive(dv[i], i < 2 ? 0 : i == 2 ? test != 1 : test == 1); int z[6] = {0, 1, 4, 5, 6, 7}; for (int i = 0; i < 6; i++) sim_drive(io[z[i]], 0); al = dv[0]; be = dv[1];
    sim_settle(200000);
}
static int unsettled = 0, kv = 0, pv = 0; static int addr(void) { int v = 0, i; for (i = 0; i < 6; i++) v |= (1 - sim_get(pl[i])) << i; for (i = 0; i < 4; i++) v |= sim_get(pg[i]) << (6 + i); v |= (1 - sim_get(pg[4])) << 10; return v < 0x700 ? v : 0x700 | (v & 63); }
static void start(void) { for (int i = 0; i < 4; i++) sim_drive(io[4 + i], 0); sim_drive(al, 0); sim_drive(be, 0); sim_drive(io[0], 0); sim_drive(io[1], 0); if (test == 1) for (int b = 0; b < 8; b++) sim_drive(pads[b], 1); sim_set_all(st); unsettled = 0; }
static void cycle(int i, int first) {
    int v = inp[i]; for (int b = 0; b < 4; b++) sim_drive(io[4 + b], v >> b & 1); sim_drive(al, v >> 4 & 1); sim_drive(be, v >> 5 & 1); sim_drive(io[1], v >> 6 & 1); int a = 0x3c0, sl = 0; if (test == 1 && !first) { a = addr(); sl = sim_get(io[13]) && sim_get(io[14]); }
    for (int q = 0; q < 4; q++) { if (test == 1 && q == 1) { int w = sl ? 0 : ext[a]; for (int b = 0; b < 8; b++) sim_drive(pads[b], 1 - (w >> b & 1)); } sim_drive(io[0], 1 - (q & 1)); unsettled += sim_settle(6000); if (lk_) look(); }
}
static void sums(u64 *o) { int k = 0; for (int g = 0; g < gn; g++) { u64 x = 0; for (int i = 0; i < gl[g]; i++) x = (x << 1 | x >> 63) ^ (u64)(sim_get(gw[k++]) & 1) * 0x9E3779B97F4A7C15ULL; o[g] = x; } }
static void forget(Isl *I) { if (I->kw) memset(I->tab, 0xff, (size_t)16 * I->kw << I->bits); else memset(I->dir, 0, sizeof(u16) << I->bits); I->fresh = 0; }
int main(int ac, char **av) {
    load(av[1]); int part = atoi(av[4]), parts = atoi(av[5]), LIM = ac > 6 ? atoi(av[6]) : 0, ST = ac > 7 ? atoi(av[7]) : 8, SK = ac > 8 ? atoi(av[8]) : 0; static const char *nm[] = {"program", "registers", "memory", "display", "pads", "clocks", "swing"};
    flt = calloc(N, 1); drivn = calloc(N, 1); age = calloc(N, sizeof(int)); u64 *base = malloc(8 * (size_t)cyc_n * gn), s[16]; int nl = 0, *l = malloc(4 * 20000), x; FILE *q = fopen(av[2], "r"); while (fscanf(q, "%d", l + nl) == 1) nl++; fclose(q); int total = NT; for (int i = 0; i < NR; i++) total += __builtin_popcountll(r_mask[i]); int *pos = malloc(4 * total), *of = malloc(4 * total); for (int i = 0; i < total; i++) pos[i] = -1; for (int k = 0; k < NI; k++) for (int j = 0; j < is[k].ntr; j++) { pos[ltr[is[k].tr0 + j]] = is[k].tr0 + j; of[ltr[is[k].tr0 + j]] = k; }
    for (x = -2 + (LIM ? 0 : 1); x < nl; x += x < 0 ? 1 : parts) {                    /* -2: the healthy chip while its charge leaks, -1: the healthy chip */
        if (x == 0) x = part; if (x >= nl) break; int t = x >= 0 ? l[x] : -1, kind = -1, i, lost = 0; Isl *I = 0; if (x == -2) { /* first the base without leakage */ } if (t >= 0) { if (pos[t] < 0) { printf("%d -1 no-island\n", t); continue; } I = &is[of[t]]; cut_pos = pos[t]; cut_mode = 1; forget(I); }
        int leak = LIM && x != -2; start(); memset(age, 0, sizeof(int) * N);
        for (i = 0; i < cyc_n; i++) {
            lk_ = leak && i % ST == 0; only = t >= 0 ? of[t] : -1; if (lk_) memset(drivn, 0, N); cycle(i, i == 0);
            if (lk_) { int any = 0; for (int m = 0; m < (only >= 0 ? is[only].nn : N); m++) { int n = only >= 0 ? lnd[is[only].nd0 + m] : m; if (isl_of[n] < 0) continue; if (drivn[n]) age[n] = 0; else { age[n] += ST; if (age[n] >= LIM) { age[n] = 0; turn(n); lost++; any = 1; } } } lk_ = 0; if (any) sim_settle(6000); }
            sums(s); if ((LIM ? x == -2 : x == -1)) { memcpy(base + (size_t)i * gn, s, 8 * gn); if (ad[i] >= 0 && addr() != ad[i]) { printf("the two simulators part at cycle %d: %x, %x\n", i, addr(), ad[i]); return 1; } continue; }
            if (i >= SK) { for (int g = 0; g < gn && kind < 0; g++) if (s[g] != base[(size_t)i * gn + g]) kind = g; } if (unsettled > 200) kind = 6; if (kind >= 0) break;
        }
        if (t >= 0) { FILE *o = fopen(av[3], "a"); fprintf(o, "%d %d %s\n", t, kind < 0 ? -1 : i, kind < 0 ? "none" : nm[kind]); fclose(o); cut_pos = -1; cut_mode = 0; forget(I); } else if (part == 0) { printf("healthy chip%s: %s at cycle %d of %d, unsettled %d, charges lost %d\n", leak ? ", charge leaks" : "", kind < 0 ? "as expected" : nm[kind], i, cyc_n, unsettled, lost); fflush(stdout); }
    }
    return 0;
}
