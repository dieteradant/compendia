#include "ps1.h"

void *memcpy(void *d, const void *s, unsigned n) {
  u8 *a = d; const u8 *b = s;
  if (!(((u32)a | (u32)b) & 3)) for (; n >= 4; n -= 4, a += 4, b += 4) *(u32 *)a = *(const u32 *)b;
  while (n--) *a++ = *b++;
  return d;
}
void *memset(void *d, int c, unsigned n) { u8 *a = d; while (n--) *a++ = c; return d; }
static void delay(int n) { while (n--) __asm__ volatile("nop"); }

// ---- controller (SIO0, polled) ----
#define JOY_DATA R8(0x1F801040)
#define JOY_STAT R32(0x1F801044)
#define JOY_MODE R16(0x1F801048)
#define JOY_CTRL R16(0x1F80104A)
#define JOY_BAUD R16(0x1F80104E)
volatile u32 ticks; u32 pad_now, pad_edge; int pad_ok;

static int joy(int b, int last) {
  int t;
  for (t = 2000; !(JOY_STAT & 1); ) if (!--t) return -1;
  JOY_DATA = b;
  for (t = 2000; !(JOY_STAT & 2); ) if (!--t) return -1;
  int r = JOY_DATA;
  if (!last) {                                   // pad pulses /ACK when ready for the next byte
    for (t = 400; !(JOY_STAT & 0x200); ) if (!--t) return -1;
    for (t = 400; (JOY_STAT & 0x80) && --t; ) {}
    JOY_CTRL |= 0x10; I_STAT = ~0x80u;
  }
  return r;
}
static void pad_poll(void) {
  u32 now = 0; int ok = 0;
  JOY_CTRL = 0x1003 | 0x10; delay(300);
  while (JOY_STAT & 2) (void)JOY_DATA;
  if (joy(0x01, 0) >= 0) {
    int id = joy(0x42, 0);
    if (id >= 0 && joy(0, 0) >= 0) {
      int a = joy(0, 0), b = joy(0, (id & 15) == 1);
      if (a >= 0 && b >= 0) { now = (~(a | b << 8)) & 0xFFFF; ok = 1; }
    }
  }
  JOY_CTRL = 0;
  pad_ok = ok; pad_edge |= now & ~pad_now; pad_now = now;
}
u32 pad_take(void) { u32 e = pad_edge; pad_edge = 0; return e; }

void pump(void) { if (I_STAT & 1) { I_STAT = ~1u; ticks++; pad_poll(); } }
void vsync(void) { u32 t = ticks; while (ticks == t) pump(); }

// ---- GPU ----
#define DL_WORDS 14000
static u32 dl[2][DL_WORDS]; static u32 *dp, *dtail; static int cur; 
void (*busy_hook)(int);
static void gpu_ready(void) { while (!(GP1 & 0x04000000)) {} }
static void dma2_wait(void) { while (R32(0x1F8010A8) & 0x01000000) {} }

void gpu_upload(int x, int y, int w, int h, const void *data) {  // w * h must be a multiple of 16
  dma2_wait(); gpu_ready(); GP1 = 0x04000000;
  GP0 = 0x01000000; GP0 = 0xA0000000; GP0 = y << 16 | x; GP0 = h << 16 | w;
  GP1 = 0x04000002;
  R32(0x1F8010A0) = (u32)data & 0xFFFFFF; R32(0x1F8010A4) = (u32)(w * h / 16) << 16 | 8; R32(0x1F8010A8) = 0x01000201;
  dma2_wait(); gpu_ready(); GP1 = 0x04000000; GP0 = 0x01000000;
}
u32 *prim(int n) {
  if (dp + n + 1 > dl[cur] + DL_WORDS - 8) dp = dtail;   // list full: overwrite the last packet instead of memory
  else if (dtail) *dtail = (*dtail & 0xFF000000) | ((u32)dp & 0xFFFFFF);
  u32 *p = dp; *p = n << 24 | 0xFFFFFF; dtail = p; dp += n + 1; return p + 1;
}
void clip(int x0, int y0, int x1, int y1) {
  int oy = cur ? 240 : 0; u32 *p = prim(2);
  p[0] = 0xE3000000 | (y0 + oy) << 10 | x0; p[1] = 0xE4000000 | (y1 + oy - 1) << 10 | (x1 - 1);
}
void rect(int x, int y, int w, int h, u32 c) {
  if (w <= 0 || h <= 0) return;
  u32 *p = prim(3); p[0] = 0x60000000 | c; p[1] = y << 16 | (x & 0xFFFF); p[2] = h << 16 | w;
}
void grad(int x, int y, int w, int h, u32 l, u32 r) {
  u32 *p = prim(8);
  p[0] = 0x38000000 | l; p[1] = y << 16 | x; p[2] = r; p[3] = y << 16 | (x + w);
  p[4] = l; p[5] = (y + h) << 16 | x; p[6] = r; p[7] = (y + h) << 16 | (x + w);
}
void frame_begin(u32 bg) {
  dp = dl[cur]; dtail = 0; int oy = cur ? 240 : 0;
  clip(0, 0, SCRW, SCRH);
  u32 *p = prim(1); p[0] = 0xE5000000 | oy << 11;
  p = prim(3); p[0] = 0x02000000 | bg; p[1] = oy << 16; p[2] = SCRH << 16 | SCRW;
}
void frame_end(void) {
  dma2_wait(); gpu_ready();
  GP1 = 0x04000002;
  R32(0x1F8010A0) = (u32)dl[cur] & 0xFFFFFF; R32(0x1F8010A4) = 0; R32(0x1F8010A8) = 0x01000401;
  dma2_wait(); gpu_ready();
  pump(); vsync();                                 // drop a late blank first, so the flip never tears
  GP1 = 0x05000000 | (cur ? 240 : 0) << 10;
  cur ^= 1;
}
void draw_now(int x, int y, int w, int h, u32 c) {
  int oy = cur ? 0 : 240;                          // the buffer on screen is the other one
  dma2_wait(); gpu_ready(); GP1 = 0x04000000;
  GP0 = 0xE3000000 | oy << 10; GP0 = 0xE4000000 | (oy + 239) << 10 | (SCRW - 1); GP0 = 0xE5000000 | oy << 11;
  GP0 = 0x60000000 | c; GP0 = y << 16 | x; GP0 = h << 16 | w;
}

// ---- CD-ROM (polled) ----
#define CD(n) R8(0x1F801800 + (n))
static u8 cd_resp[16]; static u32 busy_from;
static void busy_tick(void) {
  u32 t = ticks; pump();
  if (t != ticks && busy_hook) busy_hook(ticks - busy_from);
}
static int cd_wait(u32 limit) {                    // returns INT number, 0 on time-out
  u32 t0 = ticks; int i;
  for (;;) {
    CD(0) = 1; i = CD(3) & 7;
    if (i) break;
    busy_tick(); if (ticks - t0 > limit) return 0;
  }
  return i;
}
static void cd_ack(void) {
  int n = 0; CD(0) = 1;
  while ((CD(0) & 0x20) && n < 16) cd_resp[n++] = CD(1);
  CD(0) = 1; CD(3) = 0x1F; delay(20);
}
static int cd_cmd(int c, const u8 *arg, int n) {   // 0 = acknowledged
  u32 t0 = ticks;
  while (CD(0) & 0x80) { busy_tick(); if (ticks - t0 > 120) return -1; }
  CD(0) = 1; CD(3) = 0x5F; delay(20);              // drop stale interrupts and parameters
  CD(0) = 0; while (n--) CD(2) = *arg++;
  CD(0) = 0; CD(1) = c;
  for (;;) {
    int i = cd_wait(180);
    if (!i) return -1;
    cd_ack();
    if (i == 5) return -2;
    if (i == 3) return 0;                          // anything else is left over from an older command
  }
}
static u8 bcd(u32 v) { return v / 10 << 4 | v % 10; }
static void msf(u32 lba, u8 *o) { lba += 150; o[0] = bcd(lba / 4500); o[1] = bcd(lba / 75 % 60); o[2] = bcd(lba % 75); }

int cd_init(void) {
  static const u8 mode = 0xA0;                     // double speed, deliver header + data
  R32(0x1F801020) = 0x1325; 
  CD(0) = 1; CD(3) = 0x1F; CD(2) = 0x1F;
  CD(0) = 0; CD(3) = 0;
  busy_from = ticks;
  if (cd_cmd(0x0A, 0, 0)) return -1;
  int i = cd_wait(300); cd_ack(); if (i != 2) return -1;
  return cd_cmd(0x0E, &mode, 1);
}
int cd_read(u32 lba, u32 count, void *dst) {
  u32 *d = dst; int tries = 0; busy_from = ticks;
  while (count) {
    u8 pos[3]; msf(lba, pos); int bad = 1;
    if (++tries > 8) return -1;
    if (tries > 1) { if (cd_init()) continue; }
    if (cd_cmd(2, pos, 3) || cd_cmd(6, 0, 0)) continue;
    bad = 0;
    while (count) {
      int i = cd_wait(240);
      if (i != 1) { bad = 1; cd_ack(); break; }
      CD(0) = 0; CD(3) = 0; CD(3) = 0x80;          // ask for the sector
      for (u32 t = 100000; !(CD(0) & 0x40) && --t; ) {}
      u8 h[12]; for (int k = 0; k < 12; k++) h[k] = CD(2);
      msf(lba, pos);
      if (h[0] != pos[0] || h[1] != pos[1] || h[2] != pos[2]) { cd_ack(); bad = 1; break; }
      R32(0x1F8010B0) = (u32)d & 0xFFFFFF; R32(0x1F8010B4) = 0x00010200; R32(0x1F8010B8) = 0x11000000;
      while (R32(0x1F8010B8) & 0x01000000) {}
      cd_ack();
      d += 512; lba++; count--; tries = 0;
      busy_tick();
    }
    if (!cd_cmd(9, 0, 0)) { cd_wait(120); cd_ack(); }
    if (!bad) break;
  }
  return 0;
}

void hw_init(void) {
  I_MASK = 0; I_STAT = 0;
  R32(0x1F8010A8) = 0; R32(0x1F8010B8) = 0;
  DPCR = 0x07654321 | 0x800 | 0x8000;              // enable GPU and CD-ROM channels
  JOY_CTRL = 0x40; delay(100); JOY_CTRL = 0; JOY_MODE = 0x0D; JOY_BAUD = 0x88;
  GP1 = 0; GP1 = 0x03000001;
  int pal = R8(0xBFC7FF52) == 'E';                 // European BIOS: use the 50 Hz picture
  GP1 = 0x08000002 | (pal ? 8 : 0);
  GP1 = 0x06000000 | (0x260 + 512 * 5) << 12 | 0x260;
  int c = pal ? 0xA3 : 0x88; GP1 = 0x07000000 | (c + 120) << 10 | (c - 120);
  GP1 = 0x05000000; GP1 = 0x04000000;
  GP0 = 0xE1000400; GP0 = 0xE2000000; GP0 = 0xE6000000;
  GP0 = 0x02000000; GP0 = 0; GP0 = 0x01FF0000 | 1008; // clear VRAM
  gpu_ready();
}
