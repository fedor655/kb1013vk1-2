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


/* up to three bytes with any new value */
int main(int ac, char **av) {
  for (u32 i = 0; i < 256; i++) { u32 c = i; for (int k = 0; k < 8; k++) c = c & 1 ? c >> 1 ^ 0xEDB88320 : c >> 1; T[i] = c; }
  static u8 r[1856], z[1856], q[1856]; FILE *f = fopen(av[1], "rb"); fread(r, 1, 1856, f); fclose(f); int fill = strtol(av[2], 0, 16); for (int p = 0; p < 29; p++) r[p << 6 | 63] = fill; const char *want = "7e94fc255f32db725d5aa9e196088e490c1a1443"; u32 D = crc(r, 1856) ^ 0xcb820c32, C0 = crc(z, 1856);
  static u32 V[1856][256]; static int ad[1856]; int n = 0; for (int a = 0; a < 1856; a++) if ((a & 63) != 63) { for (int x = 0; x < 256; x++) { z[a] = x; V[n][x] = crc(z, 1856) ^ C0; } z[a] = 0; ad[n++] = a; }
  int bits = 21; u32 *H = calloc((size_t)1 << bits, 4), *nx = malloc(4 * (n * 256 + 1)); static uint64_t F[1 << 18]; 
#define HS(c) ((c) * 2654435761u)
  for (int i = 0; i < n; i++) for (int x = 1; x < 256; x++) { u32 h = HS(V[i][x]); u32 id = i << 8 | x; F[h >> 14] |= 1ull << (h >> 8 & 63); nx[id] = H[h >> (32 - bits)]; H[h >> (32 - bits)] = id + 1; }
  long tested = 0; int found = 0;
#define TRY(m) { tested++; u8 h[20]; char t[41]; sha1(q, 1856, h); for (int k = 0; k < 20; k++) sprintf(t + 2 * k, "%02x", h[k]); if (!strcmp(t, want)) { found++; printf("FOUND:"); for (int a = 0; a < 1856; a++) if (q[a] != r[a]) printf(" page %d step %02X: %02X -> %02X;", a >> 6, a & 63, r[a], q[a]); printf("\n"); fflush(stdout); } }

  long total = 0; static u8 base[1856]; memcpy(base, r, 1856);
#define LOOK() { D = crc(r, 1856) ^ 0xcb820c32; total++; if (!D) { memcpy(q, r, 1856); TRY(0); } for (u32 k = H[HS(D) >> (32 - bits)]; k; k = nx[k - 1]) { u32 id = k - 1; if (V[id >> 8][id & 255] == D) { memcpy(q, r, 1856); q[ad[id >> 8]] ^= id & 255; TRY(1); } } \
    for (int i = 0; i < n; i++) for (int x = 1; x < 256; x++) { u32 c = V[i][x] ^ D, h = HS(c); if (F[h >> 14] >> (h >> 8 & 63) & 1) for (u32 k = H[h >> (32 - bits)]; k; k = nx[k - 1]) { u32 id = k - 1; if ((int)(id >> 8) > i && V[id >> 8][id & 255] == c) { memcpy(q, r, 1856); q[ad[i]] ^= x; q[ad[id >> 8]] ^= id & 255; TRY(2); } } } }
#define CP(a, b) memcpy(r + 64 * (a), base + 64 * (b), 63)
  for (int a = 0; a < 29; a++) for (int b = a + 1; b < 29; b++) { CP(a, b); CP(b, a); LOOK(); CP(a, a); CP(b, b); }
  printf("two pages swapped: %ld images, found %d\n", total, found); fflush(stdout);
  for (int a = 0; a < 29; a++) for (int b = a + 1; b < 29; b++) for (int c = b + 1; c < 29; c++) { CP(a, b); CP(b, c); CP(c, a); LOOK(); CP(a, c); CP(b, a); CP(c, b); LOOK(); CP(a, a); CP(b, b); CP(c, c); }
  printf("three pages in a ring: %ld images, found %d\n", total, found); fflush(stdout);
  for (int m = 0; m < 1 << 14; m++) { for (int k = 0; k < 14; k++) { int s = m >> k & 1; CP(2 * k, 2 * k + s); CP(2 * k + 1, 2 * k + 1 - s); } LOOK(); }
  printf("pairs of pages swapped: %ld images, found %d, tested by SHA-1 %ld\n", total, found, tested); return 0;
}
