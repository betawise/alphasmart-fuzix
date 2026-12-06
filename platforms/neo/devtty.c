#include <kernel.h>
#include <kdata.h>
#include <tty.h>
#include <devtty.h>
#include <graphics.h>
#define R8(a) (*(volatile uint8_t *)(a))
#define R16(a) (*(volatile uint16_t *)(a))
#define R32(a) (*(volatile uint32_t *)(a))
extern void lcd_init(void),lcd_putc(uint8_t),keyboard_init(void),keyboard_poll(void);
extern uint8_t lcd_font(uint8_t),console_cols,console_rows,console_mode;
static unsigned char tbuf1[TTYSIZ];
struct s_queue ttyinq[NUM_DEV_TTY+1]={{NULL,NULL,NULL,0,0,0},{tbuf1,tbuf1,tbuf1,TTYSIZ,0,TTYSIZ/2}};
tcflag_t termios_mask[NUM_DEV_TTY+1]={0,_CSYS|CSIZE|CBAUD};
void kputchar(uint_fast8_t c)
{
 uint32_t pos=R32(0x7c000);lcd_putc(c);
 if(pos<0x2ef0){R8(0x7c100+pos)=c;R32(0x7c000)=pos+1;}
}
void tty_putc(uint_fast8_t minor,uint_fast8_t c){kputchar(c);}
ttyready_t tty_writeready(uint_fast8_t minor){return TTY_READY_NOW;}
void tty_setup(uint_fast8_t minor,uint_fast8_t flags){}
void tty_sleeping(uint_fast8_t minor){}
int tty_carrier(uint_fast8_t minor){return 1;}
void tty_data_consumed(uint_fast8_t minor){}
static void geometry(void)
{
 ttydata[1].winsize.ws_row=console_rows;ttydata[1].winsize.ws_col=console_cols;
 ttydata[1].winsize.ws_xpixel=264;ttydata[1].winsize.ws_ypixel=64;
}
static const uint8_t columns[]={44,52,66,22},rows[]={8,9,10,4};
static void setmode(uint8_t mode)
{
 if(mode==console_mode)return;
 lcd_font(mode);geometry();sgrpsig(ttydata[1].pgrp,SIGWINCH);
}
int neo_tty_ioctl(uint_fast8_t minor,uarg_t request,char *data)
{
 uint8_t mode;
 struct display d;
 struct winsize w;
 if(request==GFXIOC_GETINFO||request==GFXIOC_GETMODE||request==GFXIOC_SETMODE){
  mode=console_mode;
  if(request!=GFXIOC_GETINFO){if(uget(data,&mode,1))return -1;}
  if(mode>3){udata.u_error=EINVAL;return -1;}
  if(request==GFXIOC_SETMODE){setmode(mode);return 0;}
  memset(&d,0,sizeof(d));d.mode=mode;d.width=264;d.height=64;
  d.stride=33;d.lines=64;d.vstep=d.hstep=255;d.format=FMT_MONO_BW;
  d.hardware=HW_UNACCEL;d.features=GFX_TEXT|GFX_MULTIMODE;
  d.twidth=columns[mode];d.theight=rows[mode];
  return uput(&d,data,sizeof(d));
 }
 if(request==TIOCSWINSZ){
  if(uget(data,&w,sizeof(w)))return -1;
  if((w.ws_xpixel&&w.ws_xpixel!=264)||(w.ws_ypixel&&w.ws_ypixel!=64))goto invalid;
  for(mode=0;mode<4;mode++)if(w.ws_col==columns[mode]&&w.ws_row==rows[mode]){setmode(mode);return 0;}
invalid:
  udata.u_error=EINVAL;return -1;
 }
 return tty_ioctl(minor,request,data);
}
void asneo_hardware(void)
{
 extern void interrupt(void);
 R32(0x7c000)=0;R32(0x7c008)=0;
 lcd_init();keyboard_init();geometry();
 R32(0x118)=(uint32_t)interrupt;R8(0xfffff300)=0x40;
 R16(0xfffff610)=0; /* SmallROM's timer 2 must not survive handoff. */
 R16(0xfffff600)=0;R16(0xfffff602)=0;R16(0xfffff604)=328;
 (void)R16(0xfffff60a);R16(0xfffff60a)=0;
 R16(0xfffff600)=0x0019;R32(0xfffff304)=0xfffffd;
}
void plt_interrupt(void)
{
 uint16_t status=R16(0xfffff60a);R16(0xfffff60a)=0;
 if(status&1){timer_interrupt();keyboard_poll();}
}
