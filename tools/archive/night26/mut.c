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
int main(int ac, char **av) {
    load(av[1]); scen(av[3]); int T0 = 8100, D = 16;        /* the run begins 71 cycles before the reset of the chip ends */
    if (av[2][0] == 'b') {
        boot(T0); u8 *st = malloc(N); sim_get_all(st); FILE *f = fopen(av[4], "wb"); fwrite(st, 1, N, f); int *e = evs; static u8 seen[2048]; int cov = 0, asleep = 0; clock_t t = clock();
        for (int i = 0; i < cyc_n; i++) { if (e[0] == i) shake(&e); for (int q = 0; q < 4; q++) quarter(q, rows[2 * i], rows[2 * i + 1]); u32 p = prog(); fwrite(&p, 4, 1, f); if (!seen[p & 2047]) { seen[p & 2047] = 1; cov++; } asleep += (p >> 19 & 3) == 3; if (i % D == D - 1) { u64 d[3]; deep(d); fwrite(d, 8, 3, f); } }
        fclose(f); printf("healthy chip: %d cycles, %d addresses of the program, asleep %d, unsettled %d, %.0f cycles/s\n", cyc_n, cov, asleep, unsettled, cyc_n / ((double)(clock() - t) / CLOCKS_PER_SEC)); return 0;
    }
    int mode = atoi(av[5]), part = atoi(av[6]), parts = atoi(av[7]); FILE *f = fopen(av[4], "rb"); u8 *st = malloc(N); rd(st, 1, N, f); bp = malloc(4 * cyc_n); bd = malloc(24 * (cyc_n / D + 1)); for (int i = 0; i < cyc_n; i++) { rd(bp + i, 4, 1, f); if (i % D == D - 1) rd(bd + 3 * (i / D), 8, 3, f); } fclose(f);
    sim_settle(200000); int total = nt_, *pos = malloc(4 * total), *of = malloc(4 * total); for (int i = 0; i < total; i++) pos[i] = -1; for (int k = 0; k < NI; k++) for (int j = 0; j < is[k].ntr; j++) { pos[ltr[is[k].tr0 + j]] = is[k].tr0 + j; of[ltr[is[k].tr0 + j]] = k; }
    int nl = 0, *l = malloc(4 * (total + 1)); if (ac > 9) { FILE *q = fopen(av[9], "r"); while (fscanf(q, "%d", l + nl) == 1) nl++; fclose(q); } else for (int i = 0; i < total; i++) l[nl++] = i;
    FILE *o = fopen(av[8], "a"); int lim = 200;
    for (int x = part; x < nl; x += parts) {
        int t = l[x], kind = 0, at = -1, i; if (pos[t] < 0) { fprintf(o, "%d %d -1 none\n", t, mode); continue; }
        Isl *I = &is[of[t]]; cut_pos = pos[t]; cut_mode = mode; if (I->kw) memset(I->tab, 0xff, (size_t)16 * I->kw << I->bits); else memset(I->dir, 0, sizeof(u16) << I->bits); I->fresh = 0;
        kv = 0; for (int j = 0; j < 4; j++) sim_drive(io[4 + j], 0); sim_drive(io[1], 0); sim_drive(io[0], 0); sim_set_all(st); unsettled = 0; int *e = evs;
        for (i = 0; i < cyc_n; i++) {
            if (e[0] == i) shake(&e); for (int q = 0; q < 4; q++) quarter(q, rows[2 * i], rows[2 * i + 1]);
            u32 p = prog(), d = p ^ bp[i]; if (d & 0x3fffff & ~(1u << 21)) { kind = 1; break; } if (d >> 21 & 1) { kind = 5; break; } if (d >> 22) { kind = 6; break; }
            if (i % D == D - 1) { u64 h[3]; deep(h); u64 *b = bd + 3 * (i / D); if (h[0] != b[0]) { kind = 2; break; } if (h[1] != b[1]) { kind = 3; break; } if (h[2] != b[2]) { kind = 4; break; } }
            if (unsettled > lim) { kind = 7; break; }
        }
        at = kind ? i : -1; static const char *nm[] = {"none", "program", "memory", "display", "pads", "sound", "buttons", "swing"}; fprintf(o, "%d %d %d %s %d\n", t, mode, at, nm[kind], unsettled); if (x / parts % 50 == 0) fflush(o);
        cut_pos = -1; cut_mode = 0; I = &is[of[t]]; if (I->kw) memset(I->tab, 0xff, (size_t)16 * I->kw << I->bits); else memset(I->dir, 0, sizeof(u16) << I->bits); I->fresh = 0;
    }
    fclose(o); return 0;
}
