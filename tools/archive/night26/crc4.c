/* crc4 rom.bin fill : looks for up to four bits that differ from the image with CRC32 cb820c32 and SHA-1 7e94fc25...1443 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
typedef uint32_t u32; typedef uint8_t u8; typedef uint64_t u64;
static u32 T[256]; static u32 crc(const u8 *p, int n) { u32 c = ~0u; while (n--) c = T[(c ^ *p++) & 255] ^ c >> 8; return ~c; }
static u32 rol(u32 x, int n) { return x << n | x >> (32 - n); }
static void sha1(const u8 *m, int n, u8 *o) { static u8 b[2048]; memcpy(b, m, n); int l = n; b[l++] = 0x80; while (l % 64 != 56) b[l++] = 0; u64 q = (u64)n * 8; for (int i = 7; i >= 0; i--) b[l++] = q >> 8 * i; u32 h[5] = {0x67452301, 0xEFCDAB89, 0x98BADCFE, 0x10325476, 0xC3D2E1F0};
  for (int k = 0; k < l; k += 64) { u32 w[80]; for (int i = 0; i < 16; i++) w[i] = b[k + 4 * i] << 24 | b[k + 4 * i + 1] << 16 | b[k + 4 * i + 2] << 8 | b[k + 4 * i + 3]; for (int i = 16; i < 80; i++) w[i] = rol(w[i - 3] ^ w[i - 8] ^ w[i - 14] ^ w[i - 16], 1); u32 a = h[0], c1 = h[1], c = h[2], d = h[3], e = h[4]; for (int i = 0; i < 80; i++) { u32 f, z; if (i < 20) f = (c1 & c) | (~c1 & d), z = 0x5A827999; else if (i < 40) f = c1 ^ c ^ d, z = 0x6ED9EBA1; else if (i < 60) f = (c1 & c) | (c1 & d) | (c & d), z = 0x8F1BBCDC; else f = c1 ^ c ^ d, z = 0xCA62C1D6; u32 t = rol(a, 5) + f + e + z + w[i]; e = d; d = c; c = rol(c1, 30); c1 = a; a = t; } h[0] += a; h[1] += c1; h[2] += c; h[3] += d; h[4] += e; } for (int i = 0; i < 5; i++) for (int j = 0; j < 4; j++) o[4 * i + j] = h[i] >> (24 - 8 * j); }
typedef struct { u32 c; uint16_t i, j; } P; static int cmp(const void *a, const void *b) { u32 x = ((const P *)a)->c, y = ((const P *)b)->c; return x < y ? -1 : x > y; }
int main(int ac, char **av) {
  for (u32 i = 0; i < 256; i++) { u32 c = i; for (int k = 0; k < 8; k++) c = c & 1 ? c >> 1 ^ 0xEDB88320 : c >> 1; T[i] = c; }
  static u8 r[1856], z[1856], q[1856]; FILE *f = fopen(av[1], "rb"); fread(r, 1, 1856, f); fclose(f); int fill = strtol(av[2], 0, 16); for (int p = 0; p < 29; p++) r[p << 6 | 63] = fill; const char *want = "7e94fc255f32db725d5aa9e196088e490c1a1443"; u32 D = crc(r, 1856) ^ 0xcb820c32, C0 = crc(z, 1856);
  static u32 L[14848]; static int id[14848]; int n = 0; for (int a = 0; a < 1856; a++) { if ((a & 63) == 63) continue; for (int g = 0; g < 8; g++) { z[a] = 1 << g; L[n] = crc(z, 1856) ^ C0; id[n++] = a << 3 | g; z[a] = 0; } }
  long tested = 0; int found = 0;
#define TRY(...) { int s[] = {__VA_ARGS__}; memcpy(q, r, 1856); for (int k = 0; k < (int)(sizeof s / sizeof *s); k++) q[id[s[k]] >> 3] ^= 1 << (id[s[k]] & 7); tested++; u8 h[20]; char t[41]; sha1(q, 1856, h); for (int k = 0; k < 20; k++) sprintf(t + 2 * k, "%02x", h[k]); if (!strcmp(t, want)) { found++; printf("FOUND with %d bits:", (int)(sizeof s / sizeof *s)); for (int k = 0; k < (int)(sizeof s / sizeof *s); k++) printf(" page %d step %02X bit %d (%02X -> %02X)", id[s[k]] >> 9, id[s[k]] >> 3 & 63, id[s[k]] & 7, r[id[s[k]] >> 3], q[id[s[k]] >> 3]); printf("\n"); fflush(stdout); } }
  if (!D) TRY(0, 0);
  for (int i = 0; i < n; i++) if (L[i] == D) TRY(i);
  /* pairs in 64 portions by their top six bits: 2 = pair equals D, 3 = pair equals D ^ single, 4 = two pairs */
  size_t cap = (size_t)n * n / 2 / 64 * 11 / 10; P *A = malloc(cap * sizeof(P)), *B = malloc(cap * sizeof(P)); u32 *S = malloc(4 * n); 
  static u32 SL[14848]; static int SI[14848]; for (int i = 0; i < n; i++) SI[i] = i;
  for (u32 part = 0; part < 64; part++) {
    u32 other = part ^ D >> 26; if (other < part) continue; size_t na = 0, nb = 0;
    for (int i = 0; i < n; i++) for (int j = i + 1; j < n; j++) { u32 c = L[i] ^ L[j]; if (c >> 26 == part) { if (na < cap) A[na++] = (P){c, i, j}; } if (c >> 26 == other) { if (nb < cap) B[nb++] = (P){c ^ D, i, j}; } if (part == 0 && c == D) TRY(i, j); }
    qsort(A, na, sizeof(P), cmp); qsort(B, nb, sizeof(P), cmp); size_t x = 0, y = 0;
    while (x < na && y < nb) { if (A[x].c < B[y].c) x++; else if (A[x].c > B[y].c) y++; else { size_t e = y; while (e < nb && B[e].c == A[x].c) { P u = A[x], v = B[e]; if (u.i == v.i && u.j != v.j) { } else if (u.i != v.i && u.j != v.j && u.i != v.j && u.j != v.i && u.i < v.i) TRY(u.i, u.j, v.i, v.j); e++; } x++; } }
  }
  /* three bits: single ^ D among the pairs */
  { u32 *H = calloc(1 << 20, 4); int *nx = malloc(4 * n); for (int i = 0; i < n; i++) { u32 h = L[i] * 2654435761u >> 12; nx[i] = H[h]; H[h] = i + 1; } for (int i = 0; i < n; i++) for (int j = i + 1; j < n; j++) { u32 c = L[i] ^ L[j] ^ D; for (int k = H[c * 2654435761u >> 12]; k; k = nx[k - 1]) if (L[k - 1] == c && k - 1 > j) TRY(i, j, k - 1); } }
  printf("fill %02X: tested %ld combinations by SHA-1, found %d\n", fill, tested, found); return 0;
}
