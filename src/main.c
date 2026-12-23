// Compendia: an encyclopedia reader for the PS1.
#include "ps1.h"
#include "tables.h"

// ---------------------------------------------------------------- look
#define RGB(r, g, b) ((b) << 16 | (g) << 8 | (r))
#define BG     RGB(15, 31, 42)
#define BAR    RGB(8, 18, 26)
#define PANEL  RGB(26, 49, 63)
#define AMBER  RGB(245, 179, 78)
#define CREAM  RGB(240, 232, 215)
#define MINT   RGB(127, 212, 198)
#define MUTED  RGB(136, 158, 172)
#define INK    RGB(20, 24, 30)
enum { C_TEXT, C_LINK, C_HEAD, C_MUTED, C_SEL, C_BAR, C_BARM, C_PANEL, C_BARA, C_COUNT };
static const u32 pal_def[C_COUNT][2] = { {CREAM, BG}, {AMBER, BG}, {MINT, BG}, {MUTED, BG}, {INK, AMBER},
                                         {CREAM, BAR}, {MUTED, BAR}, {CREAM, PANEL}, {AMBER, BAR} };
enum { X0 = 30, X1 = 482, TOP = 34, BOT = 210, LH = 14 };

// ---------------------------------------------------------------- text
typedef struct { u8 u, v, w, h; s8 ox, oy; u8 adv, page; } Glyph;
extern const u32 font_data[];
static const Glyph *face[4]; static int tpage;
enum { F_REG, F_BOLD, F_TITLE, F_LOGO };

static void font_init(void) {
  int np = font_data[0], n = font_data[1], n2 = font_data[2], n3 = font_data[3];
  const Glyph *g = (const Glyph *)(font_data + 4);
  face[0] = g; face[1] = g + n; face[2] = g + 2 * n; face[3] = face[2] + n2;
  const u8 *px = (const u8 *)(face[3] + n3);
  for (int i = 0; i < np; i++) gpu_upload(512 + 64 * i, 0, 64, 256, px + i * 32768);
  static u32 cl[8]; u16 *c = (u16 *)cl;
  for (int p = 0; p < C_COUNT; p++) {
    for (int i = 0; i < 16; i++) {
      int v = 0;
      for (int k = 0; k < 3; k++) {
        int f = pal_def[p][0] >> (8 * k) & 255, b = pal_def[p][1] >> (8 * k) & 255;
        v |= ((b * (15 - i) + f * i) / 15 >> 3) << (5 * k);
      }
      c[i] = i ? v | 0x8000 : 0;
    }
    gpu_upload(16 * p, 480, 16, 1, cl);
  }
}
static inline int glyph(const u8 **p) {
  int b = *(*p)++;
  if (b < 0xF0) return b - 0x20;
  return 0xD0 + ((b - 0xF0) << 8) + *(*p)++;
}
static inline const Glyph *metric(int f, int g) {
  if (g < 0 || g >= (int)sizeof fold_tab) g = 0;
  if ((f == F_TITLE && g >= 0xD0) || (f == F_LOGO && g >= 0x5F)) f = F_BOLD;
  return &face[f][g];
}
static int put(int x, int y, int f, int pal, int g) {
  const Glyph *m = metric(f, g);
  if (m->w) {
    int t = 8 + m->page;
    if (t != tpage) { tpage = t; prim(1)[0] = 0xE1000400 | t; }
    u32 *p = prim(4);
    p[0] = 0x65000000; p[1] = (y + m->oy) << 16 | ((x + m->ox) & 0xFFFF);
    p[2] = (480 << 6 | pal) << 16 | m->v << 8 | m->u; p[3] = m->h << 16 | m->w;
  }
  return x + m->adv;
}
static int width(int f, const u8 *s, int n) {
  const u8 *e = s + n; int w = 0;
  while (s < e) w += metric(f, glyph(&s))->adv;
  return w;
}
static int text(int x, int y, int f, int pal, const u8 *s, int n, int xmax) {
  const u8 *e = s + n; int dots = 3 * face[f]['.' - 32].adv;
  int cut = x + width(f, s, n) > xmax;
  while (s < e) {
    int g = glyph(&s);
    if (cut && x + metric(f, g)->adv + dots > xmax) { for (int i = 0; i < 3; i++) x = put(x, y, f, pal, '.' - 32); break; }
    x = put(x, y, f, pal, g);
  }
  return x;
}
static int len(const char *s) { int n = 0; while (s[n]) n++; return n; }
static int str(int x, int y, int f, int pal, const char *s) { return text(x, y, f, pal, (const u8 *)s, len(s), 1000); }
static char *num(char *o, u32 v) {                 // with thousands separators
  char t[16]; int n = 0, d = 0;
  do { if (d && d % 3 == 0) t[n++] = ','; t[n++] = '0' + v % 10; v /= 10; d++; } while (v);
  while (n) *o++ = t[--n];
  *o = 0; return o;
}

// ---------------------------------------------------------------- button hints
static void line(int x0, int y0, int x1, int y1, u32 c) {
  u32 *p = prim(3); p[0] = 0x40000000 | c; p[1] = y0 << 16 | x0; p[2] = y1 << 16 | x1;
}
static int icon(int x, int y, char k) {            // y = text baseline
  int t = y - 8, b = y, r = x + 11;
  switch (k) {
    case 'x': line(x, t, r, b, RGB(150, 180, 235)); line(x, b, r, t, RGB(150, 180, 235)); line(x + 1, t, r + 1, b, RGB(150, 180, 235)); line(x + 1, b, r + 1, t, RGB(150, 180, 235)); break;
    case 't': line(x + 6, t, x, b, MINT); line(x + 6, t, r + 1, b, MINT); line(x, b, r + 1, b, MINT); break;
    case 's': line(x, t, r, t, RGB(230, 160, 205)); line(r, t, r, b, RGB(230, 160, 205)); line(r, b, x, b, RGB(230, 160, 205)); line(x, b, x, t, RGB(230, 160, 205)); break;
    case 'o': { u32 c = RGB(240, 130, 120);
      line(x + 4, t, r - 4, t, c); line(r - 4, t, r, t + 3, c); line(r, t + 3, r, b - 3, c); line(r, b - 3, r - 4, b, c);
      line(r - 4, b, x + 4, b, c); line(x + 4, b, x, b - 3, c); line(x, b - 3, x, t + 3, c); line(x, t + 3, x + 4, t, c); } break;
  }
  return x + 17;
}
// "x|Open|t|Search": icon letter or short button name, then label
static void hints(const char *s) {
  int x = X0; const int y = 225;
  rect(0, BOT + 2, SCRW, SCRH - BOT - 2, BAR);
  while (*s) {
    const char *e = s; while (*e != '|') e++;
    if (e - s == 1) x = icon(x, y, *s);
    else x = text(x, y, F_BOLD, C_BARA, (const u8 *)s, e - s, 1000) + 6;
    s = e + 1; e = s; while (*e && *e != '|') e++;
    x = text(x, y, F_REG, C_BARM, (const u8 *)s, e - s, 1000) + 15;
    s = *e ? e + 1 : e;
  }
}
static void begin(void) { frame_begin(BG); tpage = -1; }
static void busy(int frames) {                     // sliding bar while the disc is being read
  if (frames < 8) return;
  int p = (frames * 7) % (SCRW + 96) - 96, a = p < 0 ? 0 : p, b = p + 96 > SCRW ? SCRW : p + 96;
  draw_now(0, TOP - 4, SCRW, 2, BAR);
  if (b > a) draw_now(a, TOP - 4, b - a, 2, AMBER);
}

// ---------------------------------------------------------------- disc data
#define KEYLEN 24
#define MAXBLK 9000
static u32 lba_txt, lba_idx, lba_key;
static struct { char magic[4]; u32 blocks, articles, entries, topics, about, pad[2]; } hdr;
static u32 keybuf[(32 + MAXBLK * KEYLEN + 4096) / 4];
#define KEYS ((const u8 *)keybuf + 32)

static void message(const char *a, const char *b, const char *hint) {
  for (int i = 0; i < 2; i++) {
    begin(); str(X0, 100, F_TITLE, C_TEXT, a); str(X0, 124, F_REG, C_MUTED, b); hints(hint); frame_end();
  }
}
static void need(u32 lba, u32 n, void *dst) {      // read or keep asking until it works
  while (cd_read(lba, n, dst)) {
    message("The disc could not be read", "Check that it is clean and the lid is closed.", "x|Try again");
    pad_take(); while (!(pad_take() & B_X)) vsync();
    cd_init();
  }
}
static int same(const u8 *a, const char *b, int n) { while (n--) if (*a++ != (u8)*b++) return 0; return 1; }
static u32 le32(const u8 *p) { return p[0] | p[1] << 8 | p[2] << 16 | (u32)p[3] << 24; }
static int disc_open(void) {
  static u32 sec[512]; u8 *s = (u8 *)sec;
  need(16, 1, s); if (!same(s + 1, "CD001", 5)) return -1;
  need(le32(s + 158), 1, s);
  for (int o = 0; o < 2048 && s[o]; o += s[o]) {
    u32 l = le32(s + o + 2);
    if (same(s + o + 33, "WIKI.TXT", 8)) lba_txt = l;
    if (same(s + o + 33, "WIKI.IDX", 8)) lba_idx = l;
    if (same(s + o + 33, "WIKI.KEY", 8)) lba_key = l;
  }
  if (!lba_txt || !lba_idx || !lba_key) return -1;
  need(lba_key, 1, keybuf); memcpy(&hdr, keybuf, 32);
  if (!same((u8 *)hdr.magic, "CMPK", 4) || hdr.blocks > MAXBLK) return -1;
  need(lba_key, (32 + hdr.blocks * KEYLEN + 2047) / 2048, keybuf);
  return 0;
}

// title index
#define NCACHE 24
static u32 cbuf[NCACHE][512]; static u32 cblk[NCACHE], cuse[NCACHE], cclock;
static const u8 *block(u32 b) {
  int v = 0;
  for (int i = 0; i < NCACHE; i++) {
    if (cuse[i] && cblk[i] == b) { cuse[i] = ++cclock; return (u8 *)cbuf[i]; }
    if (cuse[i] < cuse[v]) v = i;
  }
  need(lba_idx + b, 1, cbuf[v]); cblk[v] = b; cuse[v] = ++cclock; return (u8 *)cbuf[v];
}
typedef struct { u32 b; int i; } Pos;
static int count(u32 b) { const u8 *p = block(b); return p[0] | p[1] << 8; }
static const u8 *entry(Pos c) { const u8 *p = block(c.b); return p + (p[2 + 2 * c.i] | p[3 + 2 * c.i] << 8); }
static int step(Pos *c, int d) {                   // 0 at either end of the index
  if (d > 0) { if (c->i + 1 < count(c->b)) c->i++; else if (c->b + 1 < hdr.blocks) { c->b++; c->i = 0; } else return 0; }
  else { if (c->i) c->i--; else if (c->b) { c->b--; c->i = count(c->b) - 1; } else return 0; }
  return 1;
}
static int fold(const u8 *s, int n, u8 *o, int max) {
  const u8 *e = s + n; int k = 0;
  while (s < e && k < max) {
    int g = glyph(&s), f = g < (int)sizeof fold_tab ? fold_tab[g] : 0;
    if (f == 32 && (!k || o[k - 1] == 32)) continue;
    if (f) o[k++] = f;
  }
  return k;
}
static int cmp(const u8 *a, int na, const u8 *b, int nb) {
  for (int i = 0; ; i++) {
    if (i == na || i == nb) return na - nb;
    if (a[i] != b[i]) return a[i] - b[i];
  }
}
static Pos find(const u8 *q, int n) {
  u8 k[KEYLEN]; for (int i = 0; i < KEYLEN; i++) k[i] = i < n ? q[i] : 0;
  u32 lo = 0, hi = hdr.blocks;                     // first block whose key is >= the query
  while (lo < hi) { u32 m = (lo + hi) / 2; if (cmp(KEYS + m * KEYLEN, KEYLEN, k, KEYLEN) < 0) lo = m + 1; else hi = m; }
  Pos c = { lo ? lo - 1 : 0, 0 }; u8 f[128];
  for (;; c.b++, c.i = 0) {
    int cn = count(c.b);
    for (c.i = 0; c.i < cn; c.i++) { const u8 *e = entry(c); if (cmp(f, fold(e + 5, e[4], f, 128), q, n) >= 0) return c; }
    if (c.b + 1 == hdr.blocks) { c.i = cn - 1; return c; }
  }
}

// ---------------------------------------------------------------- article
#define ARTMAX (312 * 1024)
#define MAXLINE 14000
#define MAXLINK 12000
typedef struct { u32 a, b; u32 y; u8 style, bold; u16 link; } Line;  // style: 0 text 1 heading 2 subheading 3 bullet 4 title 5 small
typedef struct { u32 ref; u32 line; } Link;
static u32 artbuf[ARTMAX / 4]; static Line lines[MAXLINE]; static Link links[MAXLINK];
static const u8 *title; static int title_n, nlines, nlinks, doc_h;
static int scroll, target, sel;                    // sel = selected link or -1

static void add(u32 a, u32 b, int y, int style, int bold, int link) {
  if (nlines < MAXLINE) lines[nlines++] = (Line){ a, b, y, style, bold, link };
}
static int indent(int st) { return st == 3 ? 16 : 0; }
static int height(int st) { return st == 4 ? 23 : st == 1 ? 22 : st == 5 ? 13 : LH; }
static int layout_para(u32 o, u32 end, int st, int ind, int y) {
  const u8 *base = (u8 *)artbuf; int bold = 0, link = 0, first = 1;
  int f0 = st == 4 || st == 1 ? F_TITLE : st == 2 ? F_BOLD : F_REG;
  while (o < end) {
    const u8 *p = base + o, *e = base + end, *brk = 0; int w = 0, max = X1 - X0 - ind;
    int b0 = bold, l0 = link, bb = 0, bl = 0, bn = 0;
    while (p < e) {
      int c = *p;
      if (c < 0x20) {
        if (c == 4) { if (nlinks < MAXLINK) links[nlinks++] = (Link){ p[1] | p[2] << 8 | p[3] << 16, nlines }; link = nlinks; p += 4; }
        else { if (c == 5) link = 0; if (c == 6) bold = 1; if (c == 7) bold = 0; p++; }
        continue;
      }
      const u8 *q = p; int g = glyph(&p); w += metric(bold ? F_BOLD : f0, g)->adv;
      if (g == 0) { brk = p; bb = bold; bl = link; bn = nlinks; }
      else if (w > max) {
        if (brk) { p = brk; bold = bb; link = bl; nlinks = bn; } else p = q;
        break;
      } else if (g == '-' - 32) { brk = p; bb = bold; bl = link; bn = nlinks; }
    }
    u32 n = p - base; if (n == o) n = o + 1;
    add(o, n, y, st == 3 && !first ? 6 : st, b0, l0); y += height(st); o = n; first = 0;
  }
  return y;
}
static void article_layout(u32 rev) {
  const u8 *base = (u8 *)artbuf;
  u32 o = title - base; nlines = nlinks = 0;
  int y = layout_para(o, o + title_n, 4, 0, 6) + 5;
  o += title_n; u32 end = o;
  end += doc_h;                                    // body length, set by article_load
  while (o < end) {
    int st = 0, c = base[o];
    if (c == 1 || c == 2 || c == 3) { st = c; o++; } else if (c == 8) { st = 3; o++; }
    int plain = c == 8;
    u32 e = o; while (e < end && base[e] != 10) e += base[e] == 4 ? 4 : base[e] >= 0xF0 ? 2 : 1;
    if (st == 1) y += 9; if (st == 2) y += 4;
    int n0 = nlines; y = layout_para(o, e, st, indent(st), y);
    if (plain) for (int i = n0; i < nlines; i++) lines[i].style = 6;
    y += st == 1 ? 2 : st == 3 ? 2 : st == 2 ? 1 : 6;
    o = e + 1;
  }
  if (rev) {                                       // credit and web address
    u8 *t = (u8 *)artbuf + end; const u8 *s = t; char v[16];
    #define S(x) do { const char *z = x; while (*z) *t++ = *z++; } while (0)
    y += 8; int rule = y; add(0, 0, rule, 7, 0, 0); y += 8;
    S("Source: simple.wikipedia.org/wiki/"); for (int i = 0; i < title_n; i++) { *t++ = title[i] == ' ' ? '_' : title[i]; }
    y = layout_para(s - base, t - base, 5, 0, y); s = t;
    S("Revision "); char *q = v; { char r[12]; int n = 0; do r[n++] = '0' + rev % 10; while (rev /= 10); while (n) *q++ = r[--n]; *q = 0; } S(v);
    S(", by Wikipedia contributors. CC BY-SA 4.0. Shortened for this disc.");
    y = layout_para(s - base, t - base, 5, 0, y);
  }
  doc_h = y + 10;
}
static void article_load(u32 ref) {
  ref &= 0x7FFFFFFF; u32 lba = lba_txt + ref / 32, off = ref % 32 * 64;
  u8 *b = (u8 *)artbuf;
  need(lba, 2, b);
  const u8 *h = b + off; u32 body = le32(h + 4), rev = le32(h + 8); int tn = h[12];
  u32 total = off + 16 + tn + body, secs = (total + 2047) / 2048;
  if (!same(h, "CMPA", 4) || total + 4096 > ARTMAX) { body = 0; tn = 0; secs = 0; }
  if (secs > 2) need(lba + 2, secs - 2, b + 4096);
  title = h + 16; title_n = tn; doc_h = body; article_layout(rev);
  scroll = target = 0; sel = -1;
}
static int max_scroll(void) { int m = doc_h - (BOT - TOP); return m < 0 ? 0 : m; }

static void article_draw(void) {
  const u8 *base = (u8 *)artbuf;
  clip(0, TOP, SCRW, BOT);
  int lo = 0, hi = nlines;
  while (lo < hi) { int m = (lo + hi) / 2; if ((int)lines[m].y + 24 < scroll) lo = m + 1; else hi = m; }
  for (int i = lo; i < nlines; i++) {
    Line *l = &lines[i]; int y = TOP + (int)l->y - scroll; if (y > BOT) break;
    int st = l->style;
    if (st == 7) { rect(X0, y, X1 - X0, 1, PANEL); continue; }
    int x = X0 + (st == 3 || st == 6 ? 16 : 0), bl = y + (st == 4 ? 18 : st == 1 ? 17 : 11);
    if (st == 3) rect(X0 + 4, bl - 5, 5, 3, AMBER);
    int f0 = st == 4 || st == 1 ? F_TITLE : st == 2 ? F_BOLD : F_REG;
    int c0 = st == 1 || st == 2 ? C_HEAD : st == 5 ? C_MUTED : C_TEXT, bold = l->bold, link = l->link;
    // link numbers continue from the last one opened before this line
    int next = link; if (!next) { int a = 0, b = nlinks; while (a < b) { int m = (a + b) / 2; if ((int)links[m].line < i) a = m + 1; else b = m; } next = a; }
    const u8 *p = base + l->a, *e = base + l->b; int open = link != 0;
    while (p < e) {
      int c = *p;
      if (c == 4) { link = ++next; p += 4; open = 1; }
      else if (c < 0x20) { if (c == 5) link = 0; if (c == 6) bold = 1; if (c == 7) bold = 0; p++; continue; }
      if (open) {
        open = 0;
        if (link - 1 == sel) {
          int w = 0, bb = bold; const u8 *q = p;
          while (q < e && *q != 5) { if (*q < 0x20) { if (*q == 6) bb = 1; if (*q == 7) bb = 0; q++; } else w += metric(bb ? F_BOLD : f0, glyph(&q))->adv; }
          rect(x - 3, y, w + 6, LH, AMBER);
        }
        continue;
      }
      x = put(x, bl, bold ? F_BOLD : f0, link ? (link - 1 == sel ? C_SEL : C_LINK) : c0, glyph(&p));
    }
  }
  clip(0, 0, SCRW, SCRH);
  rect(0, 0, SCRW, TOP - 2, BAR);
  text(X0, 25, F_BOLD, C_BAR, title, title_n, X1 - 60);
  int m = max_scroll();
  if (m) {
    char t[8]; int pc = target * 100 / m; char *q = num(t, pc); q[0] = '%'; q[1] = 0;
    str(X1 - width(F_REG, (u8 *)t, len(t)), 25, F_REG, C_BARM, t);
    int hh = BOT - TOP, th = hh * hh / doc_h; if (th < 10) th = 10;
    rect(498, TOP, 4, hh, BAR); rect(498, TOP + (hh - th) * (scroll < m ? scroll : m) / m, 4, th, MUTED);
  }
}
static int visible(int k) { int y = lines[links[k].line].y; return y >= target && y + LH <= target + BOT - TOP; }
static void pick(int d) {
  if (!nlinks) return;
  if (sel < 0 || !visible(sel)) {                  // start from what is on screen
    int k = d > 0 ? 0 : nlinks - 1;
    while (k >= 0 && k < nlinks && !visible(k)) {
      int y = lines[links[k].line].y;
      if (d > 0 ? y >= target : y < target) break;
      k += d;
    }
    if (k < 0 || k >= nlinks) return;
    sel = k;
  } else if (sel + d >= 0 && sel + d < nlinks) sel += d;
  int y = lines[links[sel].line].y;
  if (y < target + 4) target = y - 40;
  if (y + LH > target + BOT - TOP - 4) target = y - (BOT - TOP) + 60;
}
static void section(int d) {
  int best = d > 0 ? max_scroll() : 0;
  for (int i = 0; i < nlines; i++) if (lines[i].style == 1 && (!i || lines[i - 1].style != 1)) {
    int y = lines[i].y - 4;
    if (d > 0 && y > target + 2) { best = y; break; }
    if (d < 0 && y < target - 2) best = y;
  }
  target = best;
}

// ---------------------------------------------------------------- screens
enum { S_HOME, S_SEARCH, S_ART };
static struct { u32 ref; int scroll, sel; } hist[64]; static int nh;
static u32 rng = 0x2545F491;
static u32 rnd(void) { rng ^= rng << 13; rng ^= rng >> 17; rng ^= rng << 5; return rng; }
static u32 random_ref(void) {
  rng += ticks * 2654435761u; Pos c;
  for (int k = 0; k < 20; k++) {
    c.b = rnd() % hdr.blocks; c.i = rnd() % count(c.b); u32 r = le32(entry(c));
    if (!(r >> 31)) return r;                      // skip alternative titles
  }
  return le32(entry(c));
}
static u32 cur_ref;
static void open_ref(u32 ref, int from_article) {
  if (from_article) {
    if (nh == 64) { for (int i = 1; i < 64; i++) hist[i - 1] = hist[i]; nh--; }
    hist[nh].ref = cur_ref; hist[nh].scroll = target; hist[nh].sel = sel; nh++;
  }
  cur_ref = ref & 0x7FFFFFFF; article_load(ref); pad_take();
}
static u32 rep_mask; static int rep_t;
static u32 repeat(u32 edge, u32 mask) {            // auto-repeat for held directions
  u32 h = pad_now & mask;
  if (!h || h != rep_mask) { rep_mask = h; rep_t = 0; return edge; }
  if (++rep_t > 16 && rep_t % 4 == 0) edge |= h;
  return edge;
}

static int scr_article(void) {
  static int speed;
  for (;;) {
    u32 e = repeat(pad_take(), B_LEFT | B_RIGHT | B_L1 | B_R1); int pg = BOT - TOP - LH * 2;
    if (pad_now & (B_UP | B_DOWN)) { if (speed < 36) speed++; int v = 2 + speed / 6; target += pad_now & B_DOWN ? v : -v; } else speed = 0;
    if (e & B_R1) target += pg;
    if (e & B_L1) target -= pg;
    if (e & B_R2) section(1);
    if (e & B_L2) section(-1);
    if (e & B_RIGHT) pick(1);
    if (e & B_LEFT) pick(-1);
    int m = max_scroll(); if (target > m) target = m; if (target < 0) target = 0;
    int d = target - scroll; scroll += d > 2 || d < -2 ? d / 3 + (d > 0 ? 1 : -1) : d;
    if (e & B_X && sel >= 0) { open_ref(links[sel].ref, 1); continue; }
    if (e & B_O) {
      if (!nh) return S_HOME;
      nh--; int s = hist[nh].scroll, k = hist[nh].sel; open_ref(hist[nh].ref, 0); scroll = target = s; sel = k; continue;
    }
    if (e & B_TRI) return S_SEARCH;
    if (e & B_START) return S_HOME;
    if (e & B_SEL) { open_ref(random_ref(), 1); continue; }
    begin(); article_draw();
    hints(sel >= 0 ? "x|Open link|o|Back|t|Search|START|Menu" : nlinks ? "LEFT/RIGHT|Links|o|Back|t|Search|START|Menu" : "o|Back|t|Search|SELECT|Random");
    frame_end();
  }
}

static const char keys[] = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789";
static u8 query[32]; static int qn, kx, ky, in_list; static Pos ltop; static int lsel, stale = 1;
#define ROWS 11
static int scr_search(void) {
  int quiet = 0; static struct { u8 n, redir, ok; u8 t[121]; } row[ROWS]; static int nrow; int dirty = 1;
  for (;;) {
    u32 e = repeat(pad_take(), B_UP | B_DOWN | B_LEFT | B_RIGHT | B_SQ | B_L1 | B_R1);
    if (e & B_START) return S_HOME;
    if (e & B_SEL) { nh = 0; open_ref(random_ref(), 0); return S_ART; }
    if (e & B_O) { if (in_list) in_list = 0; else return S_HOME; }
    if (e & B_SQ && qn) { qn--; stale = 1; quiet = 0; in_list = 0; }
    if (e & B_TRI && qn && qn < 30 && query[qn - 1] != ' ') { query[qn++] = ' '; stale = 1; quiet = 0; }
    int go = 0;
    if (!in_list) {
      if (e & B_UP) ky = ky ? ky - 1 : 5;
      if (e & B_DOWN) ky = ky < 5 ? ky + 1 : 0;
      if (e & B_LEFT && kx) kx--;
      if (e & B_RIGHT) { if (kx < 5) kx++; else if (!stale && nrow) { in_list = 1; } }
      if (e & B_X && qn < 30) { query[qn++] = keys[ky * 6 + kx]; stale = 1; quiet = 0; }
    } else {
      if (e & B_LEFT) in_list = 0;
      if (e & B_DOWN) { if (lsel + 1 < nrow) lsel++; else if (nrow == ROWS) { Pos c = ltop; for (int i = 0; i < ROWS; i++) if (!step(&c, 1)) goto end; step(&ltop, 1); dirty = 1; end:; } }
      if (e & B_UP) { if (lsel) lsel--; else if (step(&ltop, -1)) dirty = 1; }
      if (e & B_X && nrow) go = 1;
    }
    if (e & B_R1 && !stale) { Pos c = ltop; int k = 0; while (k < ROWS - 1 && step(&c, 1)) k++; if (k == ROWS - 1) { ltop = c; dirty = 1; } in_list = 1; }
    if (e & B_L1 && !stale) { for (int k = 0; k < ROWS - 1 && step(&ltop, -1); k++) {} dirty = 1; in_list = 1; }
    if (stale && ++quiet > 9) { ltop = qn ? find(query, qn) : find((const u8 *)"A", 1); lsel = 0; stale = 0; dirty = 1; }
    if (dirty && !stale) {
      Pos c = ltop; nrow = 0;
      do { const u8 *r = entry(c); row[nrow].n = r[4]; row[nrow].redir = r[3] >> 7; memcpy(row[nrow].t, r + 5, r[4]); nrow++; } while (nrow < ROWS && step(&c, 1));
      for (int i = 0; i < nrow; i++) { u8 f[32]; int n = fold(row[i].t, row[i].n, f, qn); row[i].ok = n == qn && !cmp(f, n, query, qn); }
      dirty = 0; if (lsel >= nrow) lsel = nrow - 1;
    }
    if (go) { Pos c = ltop; for (int i = 0; i < lsel; i++) step(&c, 1); nh = 0; open_ref(le32(entry(c)), 0); return S_ART; }

    begin();
    rect(0, 0, SCRW, TOP - 2, BAR);
    int x = str(X0, 25, F_BOLD, C_BARM, "Search"); x += 12;
    if (qn) x = text(x, 25, F_BOLD, C_BAR, query, qn, X1); else if (ticks & 32) {} else str(x + 6, 25, F_REG, C_BARM, "type a title");
    if (ticks & 16) rect(x + 1, 15, 2, 12, AMBER);
    for (int i = 0; i < 36; i++) {
      int cx = X0 + i % 6 * 27, cy = TOP + 8 + i / 6 * 27, on = !in_list && i == ky * 6 + kx;
      rect(cx, cy, 24, 24, on ? AMBER : PANEL);
      int g = keys[i] - 32; put(cx + (24 - face[F_BOLD][g].adv) / 2, cy + 16, F_BOLD, on ? C_SEL : C_PANEL, g);
    }
    int lx = X0 + 178;
    if (stale) str(lx, TOP + 19, F_REG, C_MUTED, "Searching...");
    else for (int i = 0; i < nrow; i++) {
      int y = TOP + 8 + i * 15, on = in_list && i == lsel;
      if (on) rect(lx - 6, y - 1, X1 - lx + 12, 15, AMBER);
      text(lx, y + 11, row[i].redir ? F_REG : F_BOLD, on ? C_SEL : row[i].ok ? C_TEXT : C_MUTED, row[i].t, row[i].n, X1);
    }
    hints(in_list ? "x|Open|LEFT|Letters|L1/R1|Page|o|Back" : "x|Type|s|Delete|t|Space|RIGHT|Results|o|Menu");
    frame_end();
  }
}

// A slowly turning cut gem
static int isin(int a) { return sin_tab[a & 255]; }
static void gem(int cx, int cy, int a) {
  static const s16 ring[4][2] = { {0, -62}, {46, -28}, {58, 2}, {0, 66} };   // radius, height
  int px[4][8], py[4][8], wx[4][8], wy[4][8], wz[4][8], tilt = 14 + (isin(a / 2) >> 10);
  int st = isin(tilt), ct = isin(tilt + 64);
  for (int r = 0; r < 4; r++) for (int k = 0; k < 8; k++) {
    int t = a + k * 32 + (r == 2 ? 16 : 0), x = ring[r][0] * isin(t + 64) >> 12, z = ring[r][0] * isin(t) >> 12, y = ring[r][1];
    int y2 = (y * ct - z * st) >> 12, z2 = (y * st + z * ct) >> 12, s = 4096 * 260 / (260 + z2);
    wx[r][k] = x; wy[r][k] = y2; wz[r][k] = z2;
    px[r][k] = cx + (x * s * 8 / 5 >> 12); py[r][k] = cy + (y2 * s >> 12);
  }
  for (int pass = 0; pass < 2; pass++) for (int r = 0; r < 3; r++) for (int k = 0; k < 8; k++) for (int h = 0; h < 2; h++) {
    int n = (k + 1) & 7, v[3][2];
    if (r == 0) { if (h) continue; v[0][0] = 0; v[0][1] = 0; v[1][0] = 1; v[1][1] = n; v[2][0] = 1; v[2][1] = k; }
    else if (r == 2) { if (h) continue; v[0][0] = 3; v[0][1] = 0; v[1][0] = 2; v[1][1] = k; v[2][0] = 2; v[2][1] = n; }
    else if (!h) { v[0][0] = 1; v[0][1] = k; v[1][0] = 1; v[1][1] = n; v[2][0] = 2; v[2][1] = k; }
    else { v[0][0] = 1; v[0][1] = n; v[1][0] = 2; v[1][1] = n; v[2][0] = 2; v[2][1] = k; }
    #define V(m, i) m[v[i][0]][v[i][1]]
    int cr = (V(px, 1) - V(px, 0)) * (V(py, 2) - V(py, 0)) - (V(px, 2) - V(px, 0)) * (V(py, 1) - V(py, 0));
    if ((cr > 0) != pass) continue;                // far side first, then the near side over it
    int ax = V(wx, 1) - V(wx, 0), ay = V(wy, 1) - V(wy, 0), az = V(wz, 1) - V(wz, 0), bx = V(wx, 2) - V(wx, 0), by = V(wy, 2) - V(wy, 0), bz = V(wz, 2) - V(wz, 0);
    int nx = ay * bz - az * by, ny = az * bx - ax * bz, nz = ax * by - ay * bx;
    int l = nx * 3 + ny * 5 + nz * 4, m = (nx < 0 ? -nx : nx) + (ny < 0 ? -ny : ny) + (nz < 0 ? -nz : nz) + 1;
    l = l * 24 / m; if (l < 0) l = -l; l += 26; if (!pass) l /= 2; if (l > 128) l = 128;
    u32 c = RGB(245 * l / 128, 179 * l / 128, 78 * l / 128 + 24);
    u32 *p = prim(4); p[0] = (pass ? 0x20000000 : 0x20000000) | c;
    for (int i = 0; i < 3; i++) p[1 + i] = V(py, i) << 16 | (V(px, i) & 0xFFFF);
  }
}
static int scr_home(void) {
  static int m; static const char *const item[4] = { "Search", "Topics", "Random article", "About this disc" };
  for (;;) {
    u32 e = repeat(pad_take(), B_UP | B_DOWN);
    if (e & B_DOWN) m = (m + 1) & 3;
    if (e & B_UP) m = (m + 3) & 3;
    if (e & B_TRI) return S_SEARCH;
    if (e & B_SEL) { nh = 0; open_ref(random_ref(), 0); return S_ART; }
    if (e & (B_X | B_START)) {
      if (m == 0) return S_SEARCH;
      nh = 0; open_ref(m == 1 ? hdr.topics : m == 3 ? hdr.about : random_ref(), 0); return S_ART;
    }
    begin();
    grad(0, 0, SCRW, 4, AMBER, BG);
    gem(404, 134, ticks / 2);
    str(X0 - 2, 62, F_LOGO, C_TEXT, "Compendia");
    char t[48]; char *q = num(t, hdr.articles); const char *z = " articles from Wikipedia"; while ((*q++ = *z++)) {}
    str(X0, 82, F_REG, C_MUTED, t);
    for (int i = 0; i < 4; i++) {
      int y = 104 + i * 22; if (i == m) rect(X0 - 8, y, 190, 20, AMBER);
      str(X0, y + 14, F_BOLD, i == m ? C_SEL : C_TEXT, item[i]);
    }
    if (pad_ok) hints("x|Choose|t|Search|SELECT|Random");
    else { hints(""); str(X0, 225, F_BOLD, C_BARA, "Connect a controller to port 1"); }
    frame_end();
  }
}

int main(void) {
  hw_init(); font_init(); busy_hook = busy;
  for (int i = 0; i < 2; i++) { begin(); str(X0 - 2, 62, F_LOGO, C_TEXT, "Compendia"); str(X0, 82, F_REG, C_MUTED, "Reading disc..."); frame_end(); }
  GP1 = 0x03000000;                                // picture on
  for (int i = 0; i < 5 && cd_init(); i++) {}
  if (disc_open()) for (;;) message("This disc has no articles", "The data files are missing or damaged.", "");
  int s = S_HOME; pad_take();
  for (;;) s = s == S_HOME ? scr_home() : s == S_SEARCH ? scr_search() : scr_article();
}
