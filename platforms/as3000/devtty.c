/* Early bring-up: RAM diagnostic console; hardware timer, no ROM services.
 * The mailbox is explicitly test instrumentation, not a physical serial port.
 */
#include <kernel.h>
#include <kdata.h>
#include <tty.h>
#include <devtty.h>

#define R8(a) (*(volatile uint8_t *)(a))
#define R16(a) (*(volatile uint16_t *)(a))
#define R32(a) (*(volatile uint32_t *)(a))
extern void lcd_init(void);
extern void lcd_putc(uint8_t c);
extern void keyboard_init(void);
extern void keyboard_poll(void);
static unsigned char tbuf1[TTYSIZ];
struct s_queue ttyinq[NUM_DEV_TTY+1] = {
 {NULL,NULL,NULL,0,0,0},
 {tbuf1,tbuf1,tbuf1,TTYSIZ,0,TTYSIZ/2}
};
tcflag_t termios_mask[NUM_DEV_TTY+1] = {0, _CSYS|CSIZE|CBAUD};
void kputchar(uint_fast8_t c)
{
 uint32_t pos = R32(0x3e000);
 lcd_putc(c);
 if (pos < 0x1ef0) {
  R8(0x3e100 + pos) = c;
  R32(0x3e000) = pos + 1;
 }
}
void tty_putc(uint_fast8_t minor, uint_fast8_t c) { kputchar(c); }
ttyready_t tty_writeready(uint_fast8_t minor) { return TTY_READY_NOW; }
void tty_setup(uint_fast8_t minor, uint_fast8_t flags) {}
void tty_sleeping(uint_fast8_t minor) {}
int tty_carrier(uint_fast8_t minor) { return 1; }
void tty_data_consumed(uint_fast8_t minor) {}
void as3000_hardware(void)
{
 extern void interrupt(void);
 R32(0x3e000) = 0;
 lcd_init();keyboard_init();
 ttydata[1].winsize.ws_row=4;
 ttydata[1].winsize.ws_col=40;
 /* IVR=0x40; timer interrupt source 1 is bit 1, interrupt level 6 / vector 0x46. */
 R32(0x118) = (uint32_t)interrupt;
 /* The AS3000 emulator also delivers keyboard transitions at IRQ4. */
 R32(0x110) = (uint32_t)interrupt;
 R8(0xfffff300) = 0x40;
 R16(0xfffff600) = 0;
 R16(0xfffff602) = 0;
 R16(0xfffff604) = 328;
 R16(0xfffff60a) = 0;
 /* 32.768kHz source, IRQ enabled, restart on compare, approximately 100Hz. */
 R16(0xfffff600) = 0x0019;
 R32(0xfffff304) = 0xfffffd;
}
void plt_interrupt(void)
{
 uint16_t status = R16(0xfffff60a);
 R16(0xfffff60a) = 0;
 if (status & 1) {
  uint8_t c;
  timer_interrupt();
  keyboard_poll();
  c = R8(0x3e004);
  if (c) { R8(0x3e004)=0; tty_inproc(1,c); }
 }
}
