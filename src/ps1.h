// Bare-metal PS1 hardware layer. No BIOS calls and no SDK after start-up.
#pragma once
typedef unsigned char u8; typedef unsigned short u16; typedef unsigned int u32;
typedef signed char s8; typedef short s16; typedef int s32;
#define R32(a) (*(volatile u32 *)(a))
#define R16(a) (*(volatile u16 *)(a))
#define R8(a)  (*(volatile u8 *)(a))
#define I_STAT R32(0x1F801070)
#define I_MASK R32(0x1F801074)
#define DPCR   R32(0x1F8010F0)
#define GP0    R32(0x1F801810)
#define GP1    R32(0x1F801814)

enum { SCRW = 512, SCRH = 240 };
enum { B_SEL = 1, B_START = 8, B_UP = 0x10, B_RIGHT = 0x20, B_DOWN = 0x40, B_LEFT = 0x80,
       B_L2 = 0x100, B_R2 = 0x200, B_L1 = 0x400, B_R1 = 0x800, B_TRI = 0x1000, B_O = 0x2000, B_X = 0x4000, B_SQ = 0x8000 };

void *memcpy(void *d, const void *s, unsigned n);
void *memset(void *d, int c, unsigned n);

void hw_init(void);
void vsync(void);                 // wait for the next vertical blank
void pump(void);                  // call while busy: keeps pad and clock alive
extern volatile u32 ticks;        // vertical blanks since start
extern u32 pad_now, pad_edge;     // held buttons, newly pressed since last pad_take()
extern int pad_ok;
u32 pad_take(void);

// graphics
void gpu_upload(int x, int y, int w, int h, const void *data);
void frame_begin(u32 bg);
void frame_end(void);
u32 *prim(int words);             // reserve a packet of n words in the draw list
void clip(int x0, int y0, int x1, int y1);
void rect(int x, int y, int w, int h, u32 bgr);
void grad(int x, int y, int w, int h, u32 left, u32 right);
extern void (*busy_hook)(int frames);
void draw_now(int x, int y, int w, int h, u32 bgr); // straight into the visible picture

// disc
int cd_init(void);
int cd_read(u32 lba, u32 count, void *dst);         // 2048-byte sectors, 0 = ok
