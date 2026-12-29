/* mut2.c : takes one transistor at a time out of the chip while it carries out a program of the exam (job.js) and compares it with the healthy chip in every cycle.
   mut2 job list out part parts [limit step skip]      limit > 0: the charge of a wire that nobody drives lasts only so many cycles, looked at every step cycles, nothing is compared in the first skip cycles
   out: transistor, cycle (or -1), what differed first */
#include <stdio.h>
#include <time.h>
static int cut_pos = -1, cut_mode = 0;
#include "swsim7q.c"
static int lk_ = 0, al, be;
/* ---- from leak.c: which wires hang in the air */
static u8 *flt = 0, *drivn = 0; static int *age = 0;
static void groups(Isl *I, const u64 *s, u8 *fl) {          /* marks the nodes of the island that hang in the air right now */
    int i, j, k, n = I->nn, ni = I->ni, m = 0; const u16 *a = ta + I->tr0, *b = tb + I->tr0; const int *gs = gst + I->gs0; memset(w_cs, 0, sizeof(int) * (n + 2)); memset(w_seen, 0, n);
    for (i = 0; i < ni; i++) { int q = 2 * i + BIT(s, i); for (j = gs[q]; j < gs[q + 1]; j++) { if (I->tr0 + j == cut_pos) continue; w_on[m++] = j; if (a[j] < 0x8000) w_cs[a[j] + 1]++; if (b[j] < 0x8000) w_cs[b[j] + 1]++; } }
    for (i = 0; i < n; i++) { w_cs[i + 1] += w_cs[i]; w_idx[i] = w_cs[i]; } for (i = 0; i < m; i++) { j = w_on[i]; if (a[j] < 0x8000) w_ce[w_idx[a[j]]++] = j; if (b[j] < 0x8000) w_ce[w_idx[b[j]]++] = j; }
    for (i = 0; i < n; i++) { if (w_seen[i]) continue; int g = 0, sp = 0, d = 0; w_stack[sp++] = i; w_seen[i] = 1; while (sp) { int x = w_stack[--sp]; w_grp[g++] = x; for (k = w_cs[x]; k < w_cs[x + 1]; k++) { int e = w_ce[k], o = a[e] == x ? b[e] : a[e]; if (o >= 0x8000) d = 1; else if (!w_seen[o]) { w_seen[o] = 1; w_stack[sp++] = o; } } } for (j = 0; j < g; j++) fl[lnd[I->nd0 + w_grp[j]]] = !d; }
}
static void look(void) { for (int k = 0; k < NI; k++) { Isl *I = &is[k]; groups(I, I->kw <= 1 ? &I->s1 : I->st, flt); } for (int i = 0; i < N; i++) if (isl_of[i] < 0 || !flt[i]) drivn[i] = 1; }
static void turn(int n) { int v = 1 - sim_get(n); if (pend[n] >= 0) { pend[n] = -1; evst[n]++; npend--; } set_val(n, v); push(isl_of[n]); Isl *I = &is[isl_of[n]]; int b = I->ni + bit_of[n]; if (I->kw <= 1) { if ((I->t1 >> b & 1) != (u64)v) I->t1 ^= 1ull << b; } else if (BIT(I->tgt, b) != v) FLIP(I->tgt, b); }

static void rd(void *p, size_t s, size_t n, FILE *f) { if (fread(p, s, n, f) != n) { fprintf(stderr, "short file\n"); exit(2); } }
static int *ri(size_t n, FILE *f) { int *p = malloc(4 * (n + 1)); rd(p, 4, n, f); return p; } static float *rf(size_t n, FILE *f) { float *p = malloc(4 * (n + 1)); rd(p, 4, n, f); return p; } static u8 *rb(size_t n, FILE *f) { u8 *p = malloc(n + 1); rd(p, 1, n, f); return p; }
static int h[10], *io, *pl, *pg, *pads, *gl, *gw, *ad, nx, cyc_n, gn, test; static u8 *st, *inp, *ext; static float rc;
static void load(const char *fn) {
    FILE *f = fopen(fn, "rb"); rd(h, 4, 10, f); if (h[0] != 0x4a4f4232) exit(3); int n = h[1], nd = h[2], np = h[3], nv = h[4], ns = h[5]; nx = h[6]; cyc_n = h[7]; gn = h[8]; test = h[9]; rd(&rc, 4, 1, f);
    int *ty = ri(nd, f), *g = ri(nd, f), *a = ri(nd, f), *b = ri(nd, f); float *c = rf(nd, f), *cp = rf(n, f); int *dl = ri(n, f), *ra = ri(np, f), *rbb = ri(np, f); u32 *rm = (u32 *)ri(2 * np, f); int *wl = ri(64, f), *vdd = ri(nv, f), *vss = ri(ns, f), *dv = ri(nx, f); io = ri(51, f); pl = ri(6, f); pg = ri(5, f); pads = ri(8, f); gl = ri(gn, f); int tot = 0; for (int i = 0; i < gn; i++) tot += gl[i]; gw = ri(tot, f); st = rb(n, f); inp = rb(cyc_n, f); ext = rb(0x740, f); ad = ri(cyc_n, f); fclose(f);
    sim_init(n, nd, ty, g, a, b, c); u64 *m = malloc(8 * np); for (int i = 0; i < np; i++) m[i] = rm[2 * i] | (u64)rm[2 * i + 1] << 32; sim_rom(np, ra, rbb, m, wl, rc); for (int i = 0; i < n; i++) { sim_set_cap(i, cp[i]); sim_set_delay(i, dl[i]); }
    for (int i = 0; i < nv; i++) sim_drive(vdd[i], 1); for (int i = 0; i < ns; i++) sim_drive(vss[i], 0); for (int i = 0; i < nx; i++) sim_drive(dv[i], i < 2 ? 0 : i == 2 ? !test : 1); int z[6] = {0, 1, 4, 5, 6, 7}; for (int i = 0; i < 6; i++) sim_drive(io[z[i]], 0); al = dv[0]; be = dv[1];
    sim_settle(200000);
}
static int unsettled = 0, kv = 0, pv = 0; static int addr(void) { int v = 0, i; for (i = 0; i < 6; i++) v |= (1 - sim_get(pl[i])) << i; for (i = 0; i < 4; i++) v |= sim_get(pg[i]) << (6 + i); v |= (1 - sim_get(pg[4])) << 10; return v < 0x700 ? v : 0x700 | (v & 63); }
static void start(void) { for (int i = 0; i < 4; i++) sim_drive(io[4 + i], 0); sim_drive(al, 0); sim_drive(be, 0); sim_drive(io[0], 0); if (test) for (int b = 0; b < 8; b++) sim_drive(pads[b], 1); sim_set_all(st); unsettled = 0; }
static void cycle(int i, int first) {
    int v = inp[i]; for (int b = 0; b < 4; b++) sim_drive(io[4 + b], v >> b & 1); sim_drive(al, v >> 4 & 1); sim_drive(be, v >> 5 & 1); int a = 0x3c0, sl = 0; if (test && !first) { a = addr(); sl = sim_get(io[13]) && sim_get(io[14]); }
    for (int q = 0; q < 4; q++) { if (test && q == 1) { int w = sl ? 0 : ext[a]; for (int b = 0; b < 8; b++) sim_drive(pads[b], 1 - (w >> b & 1)); } sim_drive(io[0], 1 - (q & 1)); unsettled += sim_settle(6000); if (lk_) look(); }
}
static void sums(u64 *o) { int k = 0; for (int g = 0; g < gn; g++) { u64 x = 0; for (int i = 0; i < gl[g]; i++) x = (x << 1 | x >> 63) ^ (u64)(sim_get(gw[k++]) & 1) * 0x9E3779B97F4A7C15ULL; o[g] = x; } }
static void forget(Isl *I) { if (I->kw) memset(I->tab, 0xff, (size_t)16 * I->kw << I->bits); else memset(I->dir, 0, sizeof(u16) << I->bits); I->fresh = 0; }
/* the level of every node of the island for this question with or without one transistor; dr = is it joined to a supply */
static void answer(Isl *I, const u64 *s, int cut, u64 *out, u8 *dr) {
    int keep = cut_pos, km = cut_mode; cut_pos = cut; cut_mode = 1; compute(I, s, out); cut_pos = keep; cut_mode = km; int n = I->nn; for (int i = 0; i < n; i++) dr[i] = 0;
    for (int i = 0; i < n; i++) w_seen[i] = 0; const u16 *a = ta + I->tr0, *b = tb + I->tr0;
    for (int i = 0; i < n; i++) { if (w_seen[i]) continue; int g = 0, sp = 0, d = 0; w_stack[sp++] = i; w_seen[i] = 1; while (sp) { int x = w_stack[--sp]; w_grp[g++] = x; for (int k = w_cs[x]; k < w_cs[x + 1]; k++) { int e = w_ce[k], o = a[e] == x ? b[e] : a[e]; if (o >= 0x8000) d = 1; else if (!w_seen[o]) { w_seen[o] = 1; w_stack[sp++] = o; } } } for (int j = 0; j < g; j++) dr[w_grp[j]] = d; }
}
/* why2 list jobs... : for every transistor of the list and every state its island was ever in: does it conduct, does the island answer otherwise without it, does a wire lose its supply without it */
int main(int ac, char **av) {
    int nl = 0, *l = malloc(4 * 20000); FILE *q = fopen(av[1], "r"); while (fscanf(q, "%d", l + nl) == 1) nl++; fclose(q); long long *R = calloc(nl * 5, 8); int *ex = malloc(4 * nl); for (int i = 0; i < nl; i++) ex[i] = -1;
    for (int j = 2; j < ac; j++) {
        load(av[j]); qs = calloc(NI, sizeof(u64 *)); qn = calloc(NI, 4); qm = calloc(NI, 4); for (int k = 0; k < NI; k++) forget(&is[k]); rec_on = 1; flt = calloc(N, 1); drivn = calloc(N, 1); age = calloc(N, 4); start(); for (int i = 0; i < cyc_n; i++) cycle(i, i == 0); rec_on = 0; long long tot = 0; for (int k = 0; k < NI; k++) tot += qn[k];
        int total = NT; for (int i = 0; i < NR; i++) total += __builtin_popcountll(r_mask[i]); int *pos = malloc(4 * total), *of = malloc(4 * total); for (int i = 0; i < total; i++) pos[i] = -1; for (int k = 0; k < NI; k++) for (int i = 0; i < is[k].ntr; i++) { pos[ltr[is[k].tr0 + i]] = is[k].tr0 + i; of[ltr[is[k].tr0 + i]] = k; }
        u64 *o1 = malloc(8 * 64), *o2 = malloc(8 * 64); u8 *d1 = malloc(20000), *d2 = malloc(20000); 
        for (int x = 0; x < nl; x++) { int t = l[x]; if (pos[t] < 0) { R[x * 5 + 4]++; continue; } Isl *I = &is[of[t]]; int w = I->kw ? I->kw : 1, p = pos[t], gi = -1; const int *gs = gst + I->gs0; for (int i = 0; i < I->ni && gi < 0; i++) for (int z = 0; z < 2; z++) if (p - I->tr0 >= gs[2 * i + z] && p - I->tr0 < gs[2 * i + z + 1]) { gi = 2 * i + z; break; }
            int step = qn[of[t]] > 4000 ? qn[of[t]] / 4000 : 1; for (int k = 0; k < qn[of[t]]; k += step) { const u64 *s = qs[of[t]] + (size_t)w * k; R[x * 5]++; if (BIT(s, gi >> 1) != (gi & 1)) continue; R[x * 5 + 1]++; answer(I, s, -1, o1, d1); answer(I, s, p, o2, d2); int df = 0, lost = 0; for (int i = 0; i < I->nn; i++) { if (BIT(o1, I->ni + i) != BIT(o2, I->ni + i)) { df = 1; if (ex[x] < 0) ex[x] = lnd[I->nd0 + i]; } if (d1[i] && !d2[i]) lost = 1; } R[x * 5 + 2] += df; R[x * 5 + 3] += lost; } }
        fprintf(stderr, "%s: %lld states of islands\n", av[j], tot); for (int k = 0; k < NI; k++) free(qs[k]); free(qs); free(qn); free(qm); free(pos); free(of);
    }
    for (int x = 0; x < nl; x++) printf("%d %lld %lld %lld %lld %lld %d\n", l[x], R[x * 5], R[x * 5 + 1], R[x * 5 + 2], R[x * 5 + 3], R[x * 5 + 4], ex[x]); return 0;
}
