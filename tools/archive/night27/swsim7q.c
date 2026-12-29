/* Switch-level MOS simulator core, version 7: the model of version 6 with a shorter question.
 *
 * The model (unchanged since version 3).  Nodes carry 0/1; a transistor conducts when its gate is 1 (n) or 0 (p).  A group of nodes joined by
 * conducting transistors takes the value of the driven nodes it reaches, a fight between drivers is solved as a resistive network, a group
 * without a driver keeps its charge (capacitance-weighted majority).  A node with gates on it changes after its own delay, and a change that
 * no longer holds by then is dropped; a node without gates follows at once.
 *
 * The idea.  Cut at the supplies, the chip falls apart into about a thousand islands of transistors that talk to each other only through
 * gates.  Where the nodes of an island are heading depends on nothing but its input values and the present values of its own nodes (a group in
 * which nothing has switched would only repeat its last answer, so the last look need not be part of the question).  That string of bits is
 * the question; the answer is computed once by walking through the conducting transistors and then remembered in a table, which grows when an
 * island keeps asking new questions; the answers of a small island simply stand at the number the question makes.  A program runs in loops, so
 * nearly every question has been asked before.
 *
 * Build: gcc -O3 -march=native -shared -o swsim7.dll swsim7.c -lm
 */
#include <stdlib.h>
#include <string.h>
#include <math.h>
typedef unsigned long long u64; typedef unsigned int u32; typedef unsigned short u16; typedef unsigned char u8; typedef signed char i8;
#define WHEEL 1024
#define RE(p, n, t) p = realloc(p, sizeof(t) * ((size_t)(n) + 2)); memset(p, 0, sizeof(t) * ((size_t)(n) + 2))
typedef struct { int g, a, b; float c; u8 type, rom; } Tr;
/* an island: ni inputs, nn nodes; its state is the string of kw words: input values in bits 0..ni-1, node values in bits ni..ni+nn-1.  The values
   the nodes are going to (tgt), the answers and the masks (nodes, nodes with gates) have the same layout.  s1, t1, g1, n1: the first words. */
typedef struct { u64 s1, t1, g1, n1; union { u64 *tab; u16 *dir; }; u32 mask; int kw, ni, nd0; u8 queued; int due; u32 fresh, limit; u64 *st, *tgt, *gated, *nodes; int nn, in0, tr0, ntr, gs0, bits; u32 ask, comp; } Isl;           /* kw = 0: a small one (up to 14 bits, one word) with the table dir */
#define SMALL 14
#define KNOWN 0x8000
typedef struct { int n, next; u32 st, g; int v; } Ev;
static int N = 0, NT = 0, NR = 0, NI = 0, built = 0, max_bits = 16; static Tr *tr = 0; static Isl *is = 0;
static u8 *val = 0; static i8 *drv = 0, *pend = 0; static float *cap = 0; static int *dly = 0; static u32 *evst = 0, *toggles = 0; static u8 *hasg = 0; static int *due_at = 0;
static int *isl_of = 0, *bit_of = 0, *us = 0, *ui = 0; static u16 *ub = 0;      /* uses of a net as an input: us[n]..us[n+1]: island, bit */
static int *lin = 0, *lnd = 0, *ltr = 0, *gst = 0;                             /* inputs, nodes, transistors of the islands, one after another; gst: where the transistors of every (input, type) begin */
static u16 *ta = 0, *tb = 0;                                                   /* per transistor of an island: places of its sides (0xfffe = ground, 0xffff = supply, 0x8000 | bit = driven input) */
static int *r_a = 0, *r_b = 0; static u64 *r_mask = 0; static int r_wl[64]; static float r_c = 0.1f;
static int *queue = 0, *queue2 = 0, nq = 0; static u32 gid = 1; static Ev *ev = 0; static int ev_max = 0, ev_free = -1, ev_used = 0, npend = 0, wheel[WHEEL]; static long long now_ = 0, iterations_last = 0;
static long long conflicts = 0, asked = 0, computed = 0; static int count_quiet = 0; static double *Amat = 0; static int Amax = 0;
static int *w_stack = 0, *w_grp = 0, *w_idx = 0, *w_cs = 0, *w_ce = 0, *w_on = 0; static u8 *w_seen = 0; static double *w_v = 0;

int sim_init(int nnodes, int ntr, const int *types, const int *gates, const int *as, const int *bs, const float *cond) {
    int i; N = nnodes; NT = ntr; NR = 0; built = 0; NI = 0;
    RE(tr, NT, Tr); RE(val, N, u8); RE(drv, N, i8); memset(drv, -1, N); RE(pend, N, i8); memset(pend, -1, N); RE(cap, N, float); RE(dly, N, int); RE(evst, N, u32); RE(toggles, N, u32); RE(hasg, N, u8); RE(due_at, N, int);
    for (i = 0; i < N; i++) { cap[i] = 1; dly[i] = 4 + (((u32)i * 2654435761u) >> 20 & 3); }
    for (i = 0; i < NT; i++) { tr[i] = (Tr){gates[i], as[i], bs[i], cond ? cond[i] : (types[i] == 1 ? 2.5f : 1.0f), (u8)types[i], 0}; hasg[gates[i]] = 1; }
    for (i = 0; i < WHEEL; i++) wheel[i] = -1;
    ev_free = -1; ev_used = 0; npend = 0; now_ = 0; nq = 0; gid = 1; conflicts = 0; return 0;
}
int sim_rom(int np, const int *a, const int *b, const u64 *mask, const int *wl, float c) {
    int i; NR = np; r_c = c; RE(r_a, np, int); RE(r_b, np, int); RE(r_mask, np, u64); for (i = 0; i < np; i++) { r_a[i] = a[i]; r_b[i] = b[i]; r_mask[i] = mask[i]; }
    for (i = 0; i < 64; i++) { r_wl[i] = wl[i]; if (wl[i] >= 0) hasg[wl[i]] = 1; } built = 0; return 0;
}
void sim_set_cap(int n, float c) { if (n >= 0 && n < N) cap[n] = c; }
void sim_set_delay(int n, int d) { if (n >= 0 && n < N) dly[n] = d < 1 ? 1 : (d >= WHEEL ? WHEEL - 1 : d); }
void sim_set_cond(int t, float c) { if (t >= 0 && t < NT) tr[t].c = c; built = 0; }
void sim_count_quiet(int on) { count_quiet = on; }
void sim_max_bits(int b) { max_bits = b; }

#define BIT(p, x) ((int)((p)[(x) >> 6] >> ((x) & 63) & 1))
#define FLIP(p, x) ((p)[(x) >> 6] ^= 1ULL << ((x) & 63))
static inline void flip(Isl *I, int b) { if (I->kw <= 1) I->s1 ^= 1ULL << b; else FLIP(I->st, b); }
static inline int cur_bit(const Isl *I, int b) { b += I->ni; return I->kw <= 1 ? (int)(I->s1 >> b & 1) : BIT(I->st, b); }
static inline void push(int k) { if (!is[k].queued) { is[k].queued = 1; queue[nq++] = k; } }
static inline u64 mix(u64 h) { h ^= h >> 32; h *= 0x9E3779B97F4A7C15ULL; return h ^ h >> 29; }

static int fd(int *p, int a) { while (p[a] != a) { p[a] = p[p[a]]; a = p[a]; } return a; }
static void load_state(void) {             /* values of all nets -> strings; everything is to be looked at again */
    int i, k; for (k = 0; k < NI; k++) { Isl *I = &is[k]; int w = I->kw ? I->kw : 1; memset(I->st, 0, sizeof(u64) * w); memset(I->tgt, 0, sizeof(u64) * w); I->s1 = 0; }
    for (i = 0; i < N; i++) { if (isl_of[i] >= 0 && val[i]) { Isl *I = &is[isl_of[i]]; flip(I, I->ni + bit_of[i]); FLIP(I->tgt, I->ni + bit_of[i]); } if (val[i]) for (k = us[i]; k < us[i + 1]; k++) flip(&is[ui[k]], ub[k]); }
    for (k = 0; k < NI; k++) { is[k].t1 = is[k].tgt[0]; push(k); }
}
static int by_gate(const void *a, const void *b) { const int *x = a, *y = b; return x[0] != y[0] ? x[0] - y[0] : x[1] - y[1]; }
static void build(void) {
    int i, j, k, n; for (i = 0; i < N; i++) if (built && isl_of[i] >= 0 && drv[i] < 0) val[i] = (u8)cur_bit(&is[isl_of[i]], bit_of[i]);
    for (i = 0; i < N; i++) if (pend[i] >= 0) { pend[i] = -1; evst[i]++; } npend = 0; nq = 0;
    int *p = malloc(sizeof(int) * (N + 1)), nrc = 0; for (i = 0; i < N; i++) p[i] = i;
    int total = NT; for (i = 0; i < NR; i++) total += __builtin_popcountll(r_mask[i]);
    Tr *all = malloc(sizeof(Tr) * (total + 1)); memcpy(all, tr, sizeof(Tr) * NT); for (i = 0; i < NR; i++) for (j = 0; j < 64; j++) if (r_mask[i] >> j & 1) all[NT + nrc++] = (Tr){r_wl[j], r_a[i], r_b[i], r_c, 0, 1};
    for (i = 0; i < total; i++) if (drv[all[i].a] < 0 && drv[all[i].b] < 0) p[fd(p, all[i].a)] = fd(p, all[i].b);
    RE(isl_of, N, int); RE(bit_of, N, int); for (i = 0; i < N; i++) isl_of[i] = -1;
    int *cnt = calloc(N + 1, sizeof(int)), *own = malloc(sizeof(int) * (total + 1)); u8 *used = calloc(N + 1, 1);
    for (i = 0; i < total; i++) { int a = all[i].a, b = all[i].b; own[i] = drv[a] < 0 ? fd(p, a) : drv[b] < 0 ? fd(p, b) : -1; if (own[i] >= 0) { used[a] = used[b] = 1; cnt[own[i]]++; } }
    for (k = 0; k < NI; k++) { free(is[k].st); free(is[k].tgt); free(is[k].tab); free(is[k].gated); free(is[k].nodes); }
    NI = 0; int *num = malloc(sizeof(int) * (N + 1)); for (i = 0; i < N; i++) num[i] = -1; for (i = 0; i < N; i++) if (drv[i] < 0 && used[i] && fd(p, i) == i && cnt[i]) num[i] = NI++;
    RE(is, NI, Isl); RE(lnd, N, int); RE(ltr, total, int); RE(lin, 2 * total, int); RE(ta, total, u16); RE(tb, total, u16); RE(queue, NI, int); RE(queue2, NI, int);
    for (i = 0; i < N; i++) if (drv[i] < 0 && used[i]) { k = num[fd(p, i)]; isl_of[i] = k; is[k].nn++; }
    for (n = 0, k = 0; k < NI; k++) { is[k].nd0 = n; n += is[k].nn; is[k].nn = 0; } for (i = 0; i < N; i++) if (isl_of[i] >= 0) { Isl *I = &is[isl_of[i]]; bit_of[i] = I->nn; lnd[I->nd0 + I->nn++] = i; }
    for (i = 0; i < total; i++) if (own[i] >= 0) is[num[own[i]]].ntr++; for (n = 0, k = 0; k < NI; k++) { is[k].tr0 = n; n += is[k].ntr; is[k].ntr = 0; } for (i = 0; i < total; i++) if (own[i] >= 0) { Isl *I = &is[num[own[i]]]; ltr[I->tr0 + I->ntr++] = i; }
    int *mark = malloc(sizeof(int) * (N + 1)), *mb = malloc(sizeof(int) * (N + 1)); for (i = 0; i < N; i++) mark[i] = -1; int *uc = calloc(N + 2, sizeof(int)), *srt = malloc(sizeof(int) * 2 * (total + 1)); n = 0; int ng = 0; RE(gst, 4 * total + 2 * NI, int);
    for (k = 0; k < NI; k++) {
        Isl *I = &is[k]; I->in0 = n;
#define INP(x) ({ int x_ = (x); if (mark[x_] != k) { mark[x_] = k; mb[x_] = I->ni; lin[I->in0 + I->ni++] = x_; uc[x_ + 1]++; } mb[x_]; })
        for (j = 0; j < I->ntr; j++) { const Tr *t = &all[ltr[I->tr0 + j]]; srt[2 * j] = INP(t->g) << 1 | t->type; srt[2 * j + 1] = ltr[I->tr0 + j]; for (int e = 0; e < 2; e++) { int x = e ? t->b : t->a; if (drv[x] >= 0 && hasg[x] && cap[x] >= 0) (void)INP(x); } }
        qsort(srt, I->ntr, sizeof(int) * 2, by_gate); I->gs0 = ng; int q = 0;
        for (j = 0; j < I->ntr; j++) {
            const Tr *t = &all[srt[2 * j + 1]]; ltr[I->tr0 + j] = srt[2 * j + 1]; while (q <= srt[2 * j]) gst[ng + q++] = j;
            for (int e = 0; e < 2; e++) { int x = e ? t->b : t->a; u16 v; if (drv[x] < 0) v = (u16)bit_of[x]; else if (!hasg[x] || cap[x] < 0) v = drv[x] ? 0xffff : 0xfffe; else v = (u16)(0x8000 | INP(x)); if (e) tb[I->tr0 + j] = v; else ta[I->tr0 + j] = v; }
        }
        while (q <= 2 * I->ni) gst[ng + q++] = I->ntr; ng += 2 * I->ni + 1; n += I->ni;
        int nb = I->ni + I->nn, w = nb <= 63 ? 1 : (nb + 63) / 64; I->kw = nb <= SMALL ? 0 : w; I->bits = I->ni <= 2 ? 3 : I->ni <= 4 ? 5 : 7; I->mask = (1u << I->bits) - 1; I->limit = 1u << I->bits;
        I->st = calloc(w, 8); I->tgt = calloc(w, 8); I->gated = calloc(w, 8); I->nodes = calloc(w, 8); if (I->kw) { I->tab = malloc((size_t)16 * w << I->bits); memset(I->tab, 0xff, (size_t)16 * w << I->bits); } else { I->dir = calloc((size_t)1 << nb, sizeof(u16)); I->bits = nb; }
        for (j = 0; j < I->nn; j++) { FLIP(I->nodes, I->ni + j); if (hasg[lnd[I->nd0 + j]]) FLIP(I->gated, I->ni + j); } I->g1 = I->gated[0]; I->n1 = I->nodes[0];
    }
    RE(us, N + 1, int); for (i = 0; i < N; i++) us[i + 1] = us[i] + uc[i + 1]; RE(ui, us[N], int); RE(ub, us[N], u16); memset(uc, 0, sizeof(int) * (N + 2)); for (k = 0; k < NI; k++) for (j = 0; j < is[k].ni; j++) { int x = lin[is[k].in0 + j]; ui[us[x] + uc[x]] = k; ub[us[x] + uc[x]++] = (u16)j; }
    int mt = 0, mn = 0; for (k = 0; k < NI; k++) { if (is[k].ntr > mt) mt = is[k].ntr; if (is[k].nn > mn) mn = is[k].nn; }
    RE(w_stack, mn, int); RE(w_grp, mn, int); RE(w_idx, mn, int); RE(w_cs, mn + 1, int); RE(w_ce, 2 * mt, int); RE(w_on, mt, int); RE(w_seen, mn, u8); RE(w_v, mn, double);
    Tr *keep = tr; tr = all; free(keep); /* the ROM cells stay behind the first NT entries */
    free(p); free(cnt); free(own); free(used); free(num); free(mark); free(mb); free(uc); free(srt); built = 1; load_state();
}

/* ---- the answer to a question that has not been asked before: walk through the conducting transistors of the island */
static int rec_on = 0; static u64 **qs; static int *qn, *qm;
static void note(Isl *I, const u64 *s) { int k = (int)(I - is), w = I->kw ? I->kw : 1; if (qn[k] == qm[k]) { qm[k] = qm[k] ? qm[k] * 2 : 64; qs[k] = realloc(qs[k], 8 * (size_t)w * qm[k]); } memcpy(qs[k] + (size_t)w * qn[k]++, s, 8 * w); }
static void compute(Isl *I, const u64 *s, u64 *out) {
    if (rec_on) note(I, s);
    int i, j, k, n = I->nn, ni = I->ni, m = 0; const u16 *a = ta + I->tr0, *b = tb + I->tr0; const int *gs = gst + I->gs0; computed++; I->comp++;
    memset(w_cs, 0, sizeof(int) * (n + 2)); memset(w_seen, 0, n); memset(out, 0, sizeof(u64) * (I->kw ? I->kw : 1));
    for (i = 0; i < ni; i++) { int q = 2 * i + BIT(s, i); for (j = gs[q]; j < gs[q + 1]; j++) { if (I->tr0 + j == cut_pos) continue; w_on[m++] = j; if (a[j] < 0x8000) w_cs[a[j] + 1]++; if (b[j] < 0x8000) w_cs[b[j] + 1]++; } }
    if (cut_mode == 2 && cut_pos >= I->tr0 && cut_pos < I->tr0 + I->ntr) { j = cut_pos - I->tr0; w_on[m++] = j; if (a[j] < 0x8000) w_cs[a[j] + 1]++; if (b[j] < 0x8000) w_cs[b[j] + 1]++; }
    for (i = 0; i < n; i++) { w_cs[i + 1] += w_cs[i]; w_idx[i] = w_cs[i]; }
    for (i = 0; i < m; i++) { j = w_on[i]; if (a[j] < 0x8000) w_ce[w_idx[a[j]]++] = j; if (b[j] < 0x8000) w_ce[w_idx[b[j]]++] = j; }
    for (i = 0; i < n; i++) {
        if (w_seen[i]) continue;
        int g = 0, sp = 0, d0 = 0, d1 = 0; w_stack[sp++] = i; w_seen[i] = 1;
        while (sp) {
            int x = w_stack[--sp]; w_grp[g++] = x;
            for (k = w_cs[x]; k < w_cs[x + 1]; k++) { int e = w_ce[k], o = a[e] == x ? b[e] : a[e]; if (o >= 0x8000) { int v = o == 0xffff ? 1 : o == 0xfffe ? 0 : BIT(s, o & 0x7fff); if (v) d1 = 1; else d0 = 1; } else if (!w_seen[o]) { w_seen[o] = 1; w_stack[sp++] = o; } }
        }
        if (d0 && d1) {
            int W = g + 1; conflicts++; if (Amax < g) { free(Amat); Amat = malloc(sizeof(double) * (size_t)g * (g + 1)); Amax = g; } memset(Amat, 0, sizeof(double) * (size_t)g * W); for (j = 0; j < g; j++) w_idx[w_grp[j]] = j;
            for (j = 0; j < g; j++) { int x = w_grp[j]; double *A = Amat + (size_t)j * W; for (k = w_cs[x]; k < w_cs[x + 1]; k++) { int e = w_ce[k], o = a[e] == x ? b[e] : a[e]; double c = tr[ltr[I->tr0 + e]].c; if (o == x) continue; A[j] += c; if (o >= 0x8000) { if (o == 0xffff || (o < 0xfffe && BIT(s, o & 0x7fff))) A[g] += c; } else A[w_idx[o]] -= c; } if (A[j] == 0) A[j] = 1e-9; }
            for (j = 0; j < g; j++) { double p = Amat[(size_t)j * W + j]; if (fabs(p) < 1e-12) continue; for (int r = j + 1; r < g; r++) { double f = Amat[(size_t)r * W + j]; if (f == 0) continue; f /= p; for (k = j; k <= g; k++) Amat[(size_t)r * W + k] -= f * Amat[(size_t)j * W + k]; } }
            for (j = g - 1; j >= 0; j--) { double q = Amat[(size_t)j * W + g]; for (k = j + 1; k < g; k++) q -= Amat[(size_t)j * W + k] * w_v[k]; double p = Amat[(size_t)j * W + j]; w_v[j] = fabs(p) < 1e-12 ? .5 : q / p; }
            for (j = 0; j < g; j++) if (w_v[j] > .5) FLIP(out, ni + w_grp[j]);
            continue;
        }
        int v; if (d0 || d1) v = d1; else { float c0 = 0, c1 = 0; for (j = 0; j < g; j++) { int x = w_grp[j]; float c = cap[lnd[I->nd0 + x]]; if (BIT(s, ni + x)) c1 += c; else c0 += c; } v = c1 > c0; }
        if (v) for (j = 0; j < g; j++) FLIP(out, ni + w_grp[j]);
    }
}
static inline u64 hash(const u64 *s, int kw) { u64 h = 0; for (int k = 0; k < kw; k++) h = (h ^ s[k]) * 0x9E3779B97F4A7C15ULL, h ^= h >> 31; return h; }
static void put(Isl *I, const u64 *key, const u64 *ans) {              /* the newest answer stands first in its row of two */
    int kw = I->kw; u64 *e = I->tab + (size_t)2 * kw * ((mix(kw == 1 ? key[0] : hash(key, kw)) >> 7) & I->mask & ~1u); memcpy(e + 2 * kw, e, 16 * kw); memcpy(e, key, 8 * kw); memcpy(e + kw, ans, 8 * kw);
}
static void grow(Isl *I) {                                             /* an island with many different questions gets a longer table */
    int lim = max_bits - (I->kw > 1) - (I->kw > 3); if (I->bits >= lim) { I->limit = ~0u; return; }
    u64 *old = I->tab; size_t n = (size_t)1 << I->bits; int kw = I->kw; I->bits += 2; if (I->bits > lim) I->bits = lim; I->mask = (1u << I->bits) - 1; I->limit = 1u << I->bits; I->fresh = 0; I->tab = malloc((size_t)16 * kw << I->bits); memset(I->tab, 0xff, (size_t)16 * kw << I->bits);
    for (size_t i = n; i-- > 0;) { u64 *e = old + 2 * kw * i; if (e[kw - 1] != ~0ULL) put(I, e, e + kw); } free(old);
}

static void schedule(int n, int v, int is_cur) {          /* the node is going to v from now on; is_cur: that is what it has already */
    if (pend[n] >= 0) { pend[n] = -1; evst[n]++; npend--; if (due_at[n] == (int)now_) is[isl_of[n]].due--; }
    if (is_cur) return;
    int e; if (ev_free >= 0) { e = ev_free; ev_free = ev[e].next; } else { if (ev_used == ev_max) { ev_max = ev_max ? ev_max * 2 : 65536; ev = realloc(ev, sizeof(Ev) * ev_max); } e = ev_used++; }
    int slot = (int)((now_ + dly[n]) & (WHEEL - 1)); ev[e] = (Ev){n, wheel[slot], ++evst[n], gid, v}; wheel[slot] = e; pend[n] = (i8)v; npend++; due_at[n] = (int)now_ + dly[n];
}
static void quiet_count(const Isl *I, int w, u64 q) { while (q) { int b = __builtin_ctzll(q); q &= q - 1; toggles[lnd[I->nd0 + (w << 6) + b - I->ni]]++; } }
/* looks at the queued islands; part = 1: in the middle of a moment, only those whose own nodes still have a change due at this very moment
   (the look may cancel it: the first of two simultaneous changes wins, as in a latch), the rest wait until the moment is over */
static void evaluate(int part) {
    int i, cnt = nq; memcpy(queue2, queue, sizeof(int) * cnt); nq = 0;
    for (i = 0; i < cnt; i++) {
        Isl *I = &is[queue2[i]]; if (part && !I->due) { queue[nq++] = queue2[i]; continue; }
        I->queued = 0; gid++; asked++; I->ask++; const int *nd = lnd + I->nd0 - I->ni;
        if (I->kw == 0) {
            u64 s = I->s1, o = I->dir[s]; if (!(o & KNOWN)) { compute(I, &s, &o); I->dir[s] = (u16)(o | KNOWN); } o &= KNOWN - 1;
            u64 dg = (o ^ I->t1) & I->g1, dq = (o ^ s) & I->n1 & ~I->g1; if (count_quiet && dq) quiet_count(I, 0, dq);
            I->s1 = s ^ dq; I->t1 = o; while (dg) { int b = __builtin_ctzll(dg); dg &= dg - 1; schedule(nd[b], o >> b & 1, (o ^ s) >> b & 1 ? 0 : 1); }
        } else if (I->kw == 1) {
            u64 s = I->s1, *e = I->tab + (((mix(s) >> 7) & I->mask & ~1u) << 1), o;
            if (e[0] == s) o = e[1]; else if (e[2] == s) o = e[3]; else { compute(I, &s, &o); if (++I->fresh > I->limit) grow(I); put(I, &s, &o); }
            u64 dg = (o ^ I->t1) & I->g1, dq = (o ^ s) & I->n1 & ~I->g1; if (count_quiet && dq) quiet_count(I, 0, dq);
            I->s1 = s ^ dq; I->t1 = o; while (dg) { int b = __builtin_ctzll(dg); dg &= dg - 1; schedule(nd[b], o >> b & 1, (o ^ s) >> b & 1 ? 0 : 1); }
        } else {
            int kw = I->kw, k; u64 *s = I->st, *e = I->tab + (size_t)2 * kw * ((mix(hash(s, kw)) >> 7) & I->mask & ~1u), d = 0, d2 = 0; for (k = 0; k < kw; k++) { d |= e[k] ^ s[k]; d2 |= e[2 * kw + k] ^ s[k]; }
            static u64 ans[64]; const u64 *o; if (!d) o = e + kw; else if (!d2) o = e + 3 * kw; else { compute(I, s, ans); if (++I->fresh > I->limit) grow(I); put(I, s, ans); o = ans; }
            for (k = 0; k < kw; k++) { u64 ok = o[k], c0 = s[k], dg = (ok ^ I->tgt[k]) & I->gated[k], dq = (ok ^ c0) & I->nodes[k] & ~I->gated[k]; if (count_quiet && dq) quiet_count(I, k, dq); s[k] = c0 ^ dq; I->tgt[k] = ok; while (dg) { int b = __builtin_ctzll(dg); dg &= dg - 1; schedule(nd[(k << 6) + b], ok >> b & 1, (ok ^ c0) >> b & 1 ? 0 : 1); } }
        }
    }
}
static inline void set_val(int n, int v) {
    val[n] = (u8)v; toggles[n]++; if (isl_of[n] >= 0) { Isl *I = &is[isl_of[n]]; flip(I, I->ni + bit_of[n]); }
    for (int k = us[n], e = us[n + 1]; k < e; k++) { flip(&is[ui[k]], ub[k]); push(ui[k]); }
}
void sim_drive(int n, int v) {
    if (n < 0 || n >= N) return;
    if ((drv[n] < 0) != (v < 0)) { drv[n] = (i8)v; if (v >= 0) val[n] = (u8)v; if (built) { build(); } return; }
    if (v < 0 || val[n] == v) { if (v >= 0) drv[n] = (i8)v; return; }
    drv[n] = (i8)v; if (!built) { val[n] = (u8)v; return; } set_val(n, v);
}
int sim_settle(int max_time) {
    if (!built) build(); long long t0 = now_;
    for (;;) {
        if (nq) evaluate(0);
        if (!npend) break;
        if (now_ - t0 >= max_time) { iterations_last = now_ - t0; return 1; }
        now_++; int slot = (int)(now_ & (WHEEL - 1)), e = wheel[slot]; wheel[slot] = -1;
        if (e < 0) continue;
        for (int x = e; x >= 0; x = ev[x].next) { int n = ev[x].n; if (ev[x].st == evst[n] && isl_of[n] >= 0) is[isl_of[n]].due++; }
        while (e >= 0) {
            Ev v = ev[e]; int k = isl_of[v.n]; if (v.st == evst[v.n] && pend[v.n] >= 0) { pend[v.n] = -1; npend--; if (k >= 0) is[k].due--; set_val(v.n, v.v); }
            ev[e].next = ev_free; ev_free = e; e = v.next; if (nq && e >= 0 && ev[e].g != v.g) evaluate(1);
        }
    }
    iterations_last = now_ - t0; return 0;
}
int sim_get(int n) { if (n < 0 || n >= N) return -1; if (built && isl_of[n] >= 0 && drv[n] < 0) return cur_bit(&is[isl_of[n]], bit_of[n]); return val[n]; }
void sim_get_all(u8 *out) { int i; for (i = 0; i < N; i++) out[i] = (u8)sim_get(i); }
void sim_set_all(const u8 *in) { int i; if (!built) build(); for (i = 0; i < N; i++) { if (pend[i] >= 0) { pend[i] = -1; evst[i]++; npend--; } val[i] = drv[i] >= 0 ? (u8)drv[i] : in[i]; } load_state(); }
void sim_get_toggles(u32 *out) { memcpy(out, toggles, sizeof(u32) * N); }
void sim_reset_toggles(void) { memset(toggles, 0, sizeof(u32) * N); }
long long sim_conflicts(void) { return conflicts; }
long long sim_last_iterations(void) { return iterations_last; }
void sim_set_conflict_log(int *buf, int max) { (void)buf; (void)max; }
int sim_conflict_log_count(void) { return 0; }
int sim_pending(int *out, int max) { int i, k = 0; for (i = 0; i < N && k < max; i++) if (pend[i] >= 0) out[k++] = i; return k; }
void sim_stats(long long *o) { size_t m = 0; int k; for (k = 0; k < NI; k++) m += (is[k].kw ? (size_t)16 * is[k].kw : 2) << is[k].bits; o[0] = asked; o[1] = computed; o[2] = NI; o[3] = (long long)m; }
void sim_isl(int k, int *o) { Isl *I = &is[k]; o[0] = I->ni; o[1] = I->nn; o[2] = I->ntr; o[3] = (int)I->ask; o[4] = (int)I->comp; o[5] = lnd[I->nd0]; o[6] = I->kw; o[7] = I->bits; }
int sim_quarters(int osc, int first, int count, int max_time) { int i, bad = 0; for (i = 0; i < count; i++) { sim_drive(osc, 1 - ((first + i) & 1)); bad += sim_settle(max_time); } return bad; }
/* the handheld around the chip, for speed tests: rows[0], rows[1] = pressed buttons, scan = the two pads that select them, k = the four K pads */
int sim_game(int osc, const int *scan, const int *k, const int *rows, int cycles, int max_time) {
    static int kv = -1; int i, j, bad = 0; for (i = 0; i < 4 * cycles; i++) { int v = 0; for (j = 0; j < 2; j++) if (rows[j] && sim_get(scan[j]) == 1) v |= rows[j]; if (v != kv) { kv = v; for (j = 0; j < 4; j++) sim_drive(k[j], v >> j & 1); } sim_drive(osc, 1 - (i & 1)); bad += sim_settle(max_time); } return bad;
}
