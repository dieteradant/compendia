// Build a PS1 MODE2/2352 disc image. usage: mkdisc out.bin out.cue NAME=path ...
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
typedef uint8_t u8; typedef uint32_t u32;
static u8 ef[256], eb[256]; static u32 et[256]; static FILE *out; static u32 lba;
static void init(void) {
  for (u32 i = 0; i < 256; i++) {
    u32 j = (i << 1) ^ (i & 0x80 ? 0x11D : 0); ef[i] = j; eb[i ^ (j & 255)] = i;
    u32 e = i; for (int k = 0; k < 8; k++) e = (e >> 1) ^ (e & 1 ? 0xD8018001u : 0); et[i] = e;
  }
}
static void ecc(const u8 *s, int maj, int min, int mm, int mi, u8 *d) {
  int size = maj * min;
  for (int M = 0; M < maj; M++) {
    int ix = (M >> 1) * mm + (M & 1); u8 a = 0, b = 0;
    for (int m = 0; m < min; m++) { u8 t = s[ix]; ix += mi; if (ix >= size) ix -= size; a ^= t; b ^= t; a = ef[a]; }
    a = eb[ef[a] ^ b]; d[M] = a; d[M + maj] = a ^ b;
  }
}
static u8 bcd(u32 v) { return v / 10 << 4 | v % 10; }
static void sector(const u8 *data, int sub) {
  static u8 s[2352]; memset(s, 0, sizeof s); memset(s + 1, 0xFF, 10);
  s[18] = s[22] = sub; memcpy(s + 24, data, 2048);
  u32 e = 0; for (int i = 16; i < 2072; i++) e = (e >> 8) ^ et[(e ^ s[i]) & 255];
  for (int i = 0; i < 4; i++) s[2072 + i] = e >> (8 * i);
  ecc(s + 12, 86, 24, 2, 86, s + 2076); ecc(s + 12, 52, 43, 86, 88, s + 2248);   // header counts as zero here
  u32 a = lba + 150; s[12] = bcd(a / 4500); s[13] = bcd(a / 75 % 60); s[14] = bcd(a % 75); s[15] = 2;
  if (fwrite(s, 2352, 1, out) != 1) { perror("write"); exit(1); }
  lba++;
}
static void le(u8 *p, u32 v, int n) { while (n--) { *p++ = v; v >>= 8; } }
static void both32(u8 *p, u32 v) { le(p, v, 4); for (int i = 0; i < 4; i++) p[4 + i] = v >> (24 - 8 * i); }
static void both16(u8 *p, u32 v) { p[0] = p[3] = v; p[1] = p[2] = v >> 8; }
static int rec(u8 *p, const char *name, int nl, u32 at, u32 size, int dir) {
  int n = 33 + nl + !(nl & 1), t = n + 14; memset(p, 0, t); p[0] = t; both32(p + 2, at); both32(p + 10, size);
  static const u8 date[7] = {126, 12, 23, 12, 0, 0, 0}; memcpy(p + 18, date, 7);
  p[25] = dir ? 2 : 0; both16(p + 28, 1); p[32] = nl; memcpy(p + 33, name, nl);
  u8 *x = p + n; x[4] = dir ? 0x8D : 0x0D; x[5] = 0x55; x[6] = 'X'; x[7] = 'A'; return t;
}
int main(int c, char **v) {
  init(); struct { char name[32]; char *path; u32 size, at; } f[16]; int n = 0; u8 b[2048];
  if (c < 4 || !(out = fopen(v[1], "wb"))) return 1;
  setvbuf(out, 0, _IOFBF, 1 << 20);
  u32 at = 23;
  for (int i = 3; i < c; i++, n++) {
    char *e = strchr(v[i], '='); snprintf(f[n].name, 32, "%.*s;1", (int)(e - v[i]), v[i]); f[n].path = e + 1;
    FILE *q = fopen(e + 1, "rb"); if (!q) { perror(e + 1); return 1; }
    fseek(q, 0, SEEK_END); f[n].size = ftell(q); fclose(q); f[n].at = at; at += (f[n].size + 2047) / 2048;
  }
  u32 total = at + 150;
  memset(b, 0, 2048); while (lba < 16) sector(b, 0x08);
  memset(b, 0, 2048); b[0] = 1; memcpy(b + 1, "CD001", 5); b[6] = 1; memset(b + 8, ' ', 64);
  memcpy(b + 8, "PLAYSTATION", 11); memcpy(b + 40, "COMPENDIA", 9); both32(b + 80, total);
  both16(b + 120, 1); both16(b + 124, 1); both16(b + 128, 2048); both32(b + 132, 10); le(b + 140, 18, 4); le(b + 144, 19, 4);
  b[151] = 20; b[155] = 21; rec(b + 156, "\0", 1, 22, 2048, 1); b[156] = 34;
  memset(b + 190, ' ', 813 - 190); memcpy(b + 574, "PLAYSTATION", 11);
  for (int i = 0; i < 4; i++) { memcpy(b + 813 + 17 * i, i == 0 ? "2026122312000000" : "0000000000000000", 16); b[829 + 17 * i] = 0; }
  b[881] = 1; memcpy(b + 1024, "CD-XA001", 8); sector(b, 0x09);
  memset(b, 0, 2048); b[0] = 255; memcpy(b + 1, "CD001", 5); b[6] = 1; sector(b, 0x89);
  for (int i = 0; i < 4; i++) { memset(b, 0, 2048); b[0] = 1; if (i < 2) le(b + 2, 22, 4); else b[5] = 22; b[i < 2 ? 6 : 7] = 1; sector(b, 0x89); }
  memset(b, 0, 2048); int o = rec(b, "\0", 1, 22, 2048, 1); o += rec(b + o, "\1", 1, 22, 2048, 1);
  int idx[16]; for (int i = 0; i < n; i++) idx[i] = i;
  for (int i = 0; i < n; i++) for (int j = i + 1; j < n; j++) if (strcmp(f[idx[i]].name, f[idx[j]].name) > 0) { int t = idx[i]; idx[i] = idx[j]; idx[j] = t; }
  for (int i = 0; i < n; i++) { int k = idx[i]; o += rec(b + o, f[k].name, strlen(f[k].name), f[k].at, f[k].size, 0); }
  sector(b, 0x89);
  for (int i = 0; i < n; i++) {
    if (lba != f[i].at) { fprintf(stderr, "layout error\n"); return 1; }
    FILE *q = fopen(f[i].path, "rb"); u32 s = (f[i].size + 2047) / 2048;
    while (s--) { memset(b, 0, 2048); fread(b, 1, 2048, q); sector(b, s ? 0x08 : 0x89); }
    fclose(q);
  }
  memset(b, 0, 2048); for (int i = 0; i < 150; i++) sector(b, 0x08);
  fclose(out);
  char *base = strrchr(v[1], '/'); FILE *q = fopen(v[2], "w");
  fprintf(q, "FILE \"%s\" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n", base ? base + 1 : v[1]); fclose(q);
  printf("%u sectors, %.0f of 74 minutes (%.1f%% of a 650 MB disc)\n", lba, lba / 4500.0, lba / 3330.0);
  return lba > 333000 ? 2 : 0;
}
