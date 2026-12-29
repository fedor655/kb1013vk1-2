/* mut.c : takes one transistor at a time out of the chip (or lets it conduct for ever) and runs the chip against the healthy one.
   mut in.bin base scen.bin base.bin                       the healthy chip: what it shows at every cycle
   mut in.bin test scen.bin base.bin mode part parts out [list]    mode 1 = taken out, 2 = always open; list = file with the numbers to try */
#include <stdio.h>
#include <time.h>
static int cut_pos = -1, cut_mode = 0;                      /* place of the transistor in the lists of the islands */
#include "swsim7m.c"
static int n_, nd_, np_, nv, ns, nt_, vdd[4096], vss[4096], io[51], pl[6], pg[5], ir[8], acc[4], wp[36], w0[36], rq[260], rn[260];
static void rd(void *p, size_t s, size_t n, FILE *f) { if (fread(p, s, n, f) != n) { fprintf(stderr, "short file\n"); exit(2); } }
static void load(const char *fn) {
    FILE *f = fopen(fn, "rb"); int h[6]; float rc; rd(h, 4, 6, f); rd(&rc, 4, 1, f); n_ = h[0]; nd_ = h[1]; np_ = h[2]; nv = h[3]; ns = h[4]; nt_ = h[5];
    int *ty = malloc(4 * nd_), *g = malloc(4 * nd_), *a = malloc(4 * nd_), *b = malloc(4 * nd_), *dl = malloc(4 * n_), *ra = malloc(4 * np_), *rb = malloc(4 * np_), wl[64]; float *c = malloc(4 * nd_), *cp = malloc(4 * n_); u32 *rm = malloc(8 * np_); u64 *m = malloc(8 * np_);
    rd(ty, 4, nd_, f); rd(g, 4, nd_, f); rd(a, 4, nd_, f); rd(b, 4, nd_, f); rd(c, 4, nd_, f); rd(cp, 4, n_, f); rd(dl, 4, n_, f); rd(ra, 4, np_, f); rd(rb, 4, np_, f); rd(rm, 4, 2 * np_, f); rd(wl, 4, 64, f); rd(vdd, 4, nv, f); rd(vss, 4, ns, f); rd(io, 4, 51, f); rd(pl, 4, 6, f); rd(pg, 4, 5, f); rd(ir, 4, 8, f); rd(acc, 4, 4, f); rd(wp, 4, 36, f); rd(w0, 4, 36, f); rd(rq, 4, 260, f); rd(rn, 4, 260, f); fclose(f);
    sim_init(n_, nd_, ty, g, a, b, c); for (int i = 0; i < np_; i++) m[i] = rm[2 * i] | (u64)rm[2 * i + 1] << 32; sim_rom(np_, ra, rb, m, wl, rc);
    for (int i = 0; i < n_; i++) { sim_set_cap(i, cp[i]); sim_set_delay(i, dl[i]); }
    for (int i = 0; i < nv; i++) sim_drive(vdd[i], 1); for (int i = 0; i < ns; i++) sim_drive(vss[i], 0); int z[6] = {0, 1, 4, 5, 6, 7}; for (int i = 0; i < 6; i++) sim_drive(io[z[i]], 0);
}
static int cyc_n, nev, *evs; static u8 *rows; static u32 *bp; static u64 *bd; static int kv = 0, unsettled = 0;
static void scen(const char *fn) { FILE *f = fopen(fn, "rb"); int h[2]; rd(h, 4, 2, f); cyc_n = h[0]; nev = h[1]; rows = malloc(2 * cyc_n); rd(rows, 1, 2 * cyc_n, f); long p = ftell(f); fseek(f, 0, SEEK_END); long e = ftell(f); fseek(f, p, SEEK_SET); evs = malloc(e - p + 16); if (e > p) rd(evs, 1, e - p, f); evs[(e - p) / 4] = 0x7fffffff; fclose(f); }
static void keys(int v) { if (v != kv) { kv = v; for (int j = 0; j < 4; j++) sim_drive(io[4 + j], v >> j & 1); } }
static void quarter(int q, int r3, int r4) { int v = 0; if (r3 && sim_get(io[2]) == 1) v |= r3; if (r4 && sim_get(io[3]) == 1) v |= r4; keys(v); sim_drive(io[0], 1 - (q & 1)); unsettled += sim_settle(6000); }
static u32 prog(void) { u32 v = 0; int i; for (i = 0; i < 6; i++) v |= (u32)(1 - sim_get(pl[i])) << i; for (i = 0; i < 5; i++) v |= (u32)sim_get(pg[i]) << (6 + i); for (i = 0; i < 8; i++) v |= (u32)sim_get(ir[i]) << (11 + i); return v | (u32)sim_get(io[13]) << 19 | (u32)sim_get(io[14]) << 20 | (u32)sim_get(io[12]) << 21 | (u32)sim_get(io[2]) << 22 | (u32)sim_get(io[3]) << 23; }
static u64 fold(const int *l, int n) { u64 h = 0; for (int i = 0; i < n; i++) h = (h << 1 | h >> 63) ^ (u64)(sim_get(l[i]) & 1) * 0x9E3779B97F4A7C15ULL; return h; }
static void deep(u64 *o) { o[0] = fold(rq, 260); o[1] = fold(wp, 36) ^ fold(w0, 36) * 3; o[2] = fold(io + 15, 36) ^ fold(io + 8, 4) * 5; }
static void shake(int **e) { int *p = *e, n = p[1]; u8 *s = malloc(N); sim_get_all(s); for (int i = 0; i < n; i++) { int d = p[2 + 2 * i], v = p[3 + 2 * i]; for (int b = 0; b < 4; b++) { s[rq[4 * d + b]] = v >> b & 1; s[rn[4 * d + b]] = 1 - (v >> b & 1); } } sim_set_all(s); sim_settle(6000); free(s); *e = p + 2 + 2 * n; }
static void boot(int upto) { int i, q; sim_settle(200000); sim_drive(io[1], 1); for (i = 0; i < 6; i++) for (q = 0; q < 4; q++) quarter(q, 0, 0); for (q = 0; q < 4 && (sim_get(io[13]) || sim_get(io[14])); q++) quarter(q, 0, 0); sim_drive(io[1], 0); for (i = 0; i < upto; i++) for (q = 0; q < 4; q++) quarter(q, 0, 0); }

/* ---- leakage: a node that no conducting transistor joins to a supply keeps its charge only for a while */
static int SKIP = 0; static u8 *flt = 0, *drivn = 0; static int *age = 0;
static void groups(Isl *I, const u64 *s, u8 *fl) {          /* marks the nodes of the island that hang in the air right now */
    int i, j, k, n = I->nn, ni = I->ni, m = 0; const u16 *a = ta + I->tr0, *b = tb + I->tr0; const int *gs = gst + I->gs0; memset(w_cs, 0, sizeof(int) * (n + 2)); memset(w_seen, 0, n);
    for (i = 0; i < ni; i++) { int q = 2 * i + BIT(s, i); for (j = gs[q]; j < gs[q + 1]; j++) { if (I->tr0 + j == cut_pos) continue; w_on[m++] = j; if (a[j] < 0x8000) w_cs[a[j] + 1]++; if (b[j] < 0x8000) w_cs[b[j] + 1]++; } }
    for (i = 0; i < n; i++) { w_cs[i + 1] += w_cs[i]; w_idx[i] = w_cs[i]; } for (i = 0; i < m; i++) { j = w_on[i]; if (a[j] < 0x8000) w_ce[w_idx[a[j]]++] = j; if (b[j] < 0x8000) w_ce[w_idx[b[j]]++] = j; }
    for (i = 0; i < n; i++) { if (w_seen[i]) continue; int g = 0, sp = 0, d = 0; w_stack[sp++] = i; w_seen[i] = 1; while (sp) { int x = w_stack[--sp]; w_grp[g++] = x; for (k = w_cs[x]; k < w_cs[x + 1]; k++) { int e = w_ce[k], o = a[e] == x ? b[e] : a[e]; if (o >= 0x8000) d = 1; else if (!w_seen[o]) { w_seen[o] = 1; w_stack[sp++] = o; } } } for (j = 0; j < g; j++) fl[lnd[I->nd0 + w_grp[j]]] = !d; }
}
static void look(void) { for (int k = 0; k < NI; k++) { Isl *I = &is[k]; groups(I, I->kw <= 1 ? &I->s1 : I->st, flt); } for (int i = 0; i < N; i++) if (isl_of[i] < 0 || !flt[i]) drivn[i] = 1; }
static void turn(int n) { int v = 1 - sim_get(n); if (pend[n] >= 0) { pend[n] = -1; evst[n]++; npend--; } set_val(n, v); push(isl_of[n]); Isl *I = &is[isl_of[n]]; int b = I->ni + bit_of[n]; if (I->kw <= 1) { if ((I->t1 >> b & 1) != (u64)v) I->t1 ^= 1ull << b; } else if (BIT(I->tgt, b) != v) FLIP(I->tgt, b); }
/* leak in.bin scen.bin base.bin limit step mode [file]      limit = cycles a charge lasts, step = how often it is looked at; mode 0: all nodes at once, 1: every node that ever hangs so long, one at a time (its numbers -> file) */
int main(int ac, char **av) {
    load(av[1]); scen(av[2]); int T0 = 8100, D = 16, LIM = atoi(av[4]);  SKIP = getenv("SKIP") ? atoi(getenv("SKIP")) : 0; int  ST = atoi(av[5]), mode = atoi(av[6]); FILE *f = fopen(av[3], "rb"); u8 *st = malloc(N); rd(st, 1, N, f); bp = malloc(4 * cyc_n); bd = malloc(24 * (cyc_n / D + 1)); for (int i = 0; i < cyc_n; i++) { rd(bp + i, 4, 1, f); if (i % D == D - 1) rd(bd + 3 * (i / D), 8, 3, f); } fclose(f); (void)T0;
    sim_settle(200000); flt = calloc(N, 1); drivn = calloc(N, 1); age = calloc(N, sizeof(int)); int *many = calloc(N, sizeof(int)), *cand = malloc(sizeof(int) * N), nc = 0; static const char *nm[] = {"none", "program", "memory", "display", "pads", "sound", "buttons", "swing"};
    if (ac > 8) { FILE *q = fopen(av[8], "r"); cand = malloc(4 * 20000); while (fscanf(q, "%d", cand + nc) == 1) nc++; fclose(q); }
    int part = ac > 9 ? atoi(av[9]) : 0, parts = ac > 10 ? atoi(av[10]) : 1; FILE *res = mode == 2 ? fopen(av[7], "a") : 0; int *pos = malloc(4 * nt_), *of = malloc(4 * nt_); for (int k = 0; k < NI; k++) for (int j = 0; j < is[k].ntr; j++) { pos[ltr[is[k].tr0 + j]] = is[k].tr0 + j; of[ltr[is[k].tr0 + j]] = k; }
    for (int x = mode ? part : -1; x < (mode ? nc : 0); x += parts) {
        int only = mode != 1 ? -1 : cand[x], kind = 0, i, flips = 0; if (mode == 2) { Isl *I = &is[of[cand[x]]]; cut_pos = pos[cand[x]]; cut_mode = 1; if (I->kw) memset(I->tab, 0xff, (size_t)16 * I->kw << I->bits); else memset(I->dir, 0, sizeof(u16) << I->bits); I->fresh = 0; }
        kv = 0; for (int j = 0; j < 4; j++) sim_drive(io[4 + j], 0); sim_drive(io[1], 0); sim_drive(io[0], 0); sim_set_all(st); unsettled = 0; int *e = evs; memset(age, 0, sizeof(int) * N);
        for (i = 0; i < cyc_n; i++) {
            if (e[0] == i) shake(&e); int lk = i % ST == 0; if (lk) memset(drivn, 0, N);
            for (int q = 0; q < 4; q++) { quarter(q, rows[2 * i], rows[2 * i + 1]); if (lk) look(); }
            if (lk) { int any = 0; for (int n = 0; n < N; n++) { if (isl_of[n] < 0) continue; if (drivn[n]) age[n] = 0; else { age[n] += ST; if (age[n] >= LIM) { age[n] = 0; many[n]++; if (only < 0 || only == n) { turn(n); flips++; any = 1; } } } } if (any) sim_settle(6000); }
            u32 p = prog(), d = i < SKIP ? 0 : p ^ bp[i]; if (d & 0x3fffff & ~(1u << 21)) { kind = 1; break; } if (d >> 21 & 1) { kind = 5; break; } if (d >> 22) { kind = 6; break; }
            if (i % D == D - 1 && i >= SKIP) { u64 h[3]; deep(h); u64 *b = bd + 3 * (i / D); if (h[0] != b[0]) { kind = 2; break; } if (h[1] != b[1]) { kind = 3; break; } if (h[2] != b[2]) { kind = 4; break; } } if (unsettled > 200) { kind = 7; break; }
        }
        if (x < 0) { int c = 0; for (int n = 0; n < N; n++) c += many[n] > 0; printf("charge lasts %d cycles: %s at cycle %d of %d; charges lost %d, nodes that hung so long %d\n", LIM, nm[kind], i, cyc_n, flips, c); if (ac > 7) { FILE *o = fopen(av[7], "w"); for (int n = 0; n < N; n++) if (many[n]) fprintf(o, "%d\n", n); fclose(o); } }
        else if (mode == 2) { fprintf(res, "%d 1 %d %s %d\n", cand[x], kind ? i : -1, nm[kind], unsettled); fflush(res); Isl *I = &is[of[cand[x]]]; cut_pos = -1; cut_mode = 0; if (I->kw) memset(I->tab, 0xff, (size_t)16 * I->kw << I->bits); else memset(I->dir, 0, sizeof(u16) << I->bits); I->fresh = 0; }
        else if (kind) { printf("%d %s %d %d\n", only, nm[kind], i, flips); fflush(stdout); }
    }
    return 0;
}
