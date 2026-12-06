/* Neo graphics console: direct ST7565-compatible bus, no vendor OS calls.
 * 264x64 pixels; fixed cells and a non-blinking underline cursor. */
#include <kernel.h>
#include "fonts.h"
#define R8(a) (*(volatile uint8_t *)(a))
#define R32(a) (*(volatile uint32_t *)(a))
static uint8_t fb[8][264],cells[660];
uint8_t console_row,console_col,console_cursor,console_mode,console_cols,console_rows;
static uint8_t width,height,escape,address_row,wrap;
static volatile uint8_t *bus(uint8_t chip){return (volatile uint8_t *)(chip?0x1000000:0x1008000);}
static void command(uint8_t chip,uint8_t c){bus(chip)[0]=c;}
static void flush(uint16_t x0,uint16_t x1,uint8_t y0,uint8_t y1)
{
 uint16_t x,end;uint8_t p,chip;
 for(p=y0/8;p<=y1/8;p++)for(chip=0;chip<2;chip++) {
  x=x0>chip*132?x0:chip*132;end=x1<(chip+1)*132?x1:(chip+1)*132-1;
  if(x>end)continue;
  command(chip,0xb0|p);command(chip,0x10|((x%132U)>>4));command(chip,x%132U&15);
  for(;x<=end;x++)bus(chip)[1]=fb[p][x];
 }
}
static void pixel(uint16_t x,uint8_t y,uint8_t on)
{
 uint8_t bit=1<<(y&7);
 if(on)fb[y/8][x]|=bit;else fb[y/8][x]&=~bit;
}
static void cell(uint8_t r,uint8_t c,uint8_t caret)
{
 uint8_t x,y,bits,ch=cells[(uint16_t)r*console_cols+c];
 const uint8_t *font=console_mode==1?font_5_7:console_mode==2?font_4_6:font_6_8;
 uint8_t fh=console_mode==1?7:console_mode==2?6:8;
 if(ch<32||ch>126)ch='?';
 for(y=0;y<height;y++) {
  bits=font[(uint16_t)(ch-32)*fh+(console_mode==3?y/2:y)];
  for(x=0;x<width;x++)pixel((uint16_t)c*width+x,r*height+y,
    (caret&&y==height-1)||((bits&(0x80>>(console_mode==3?x/2:x)))!=0));
 }
 flush(c*width,(c+1)*width-1,r*height,(r+1)*height-1);
}
/* Normal console cursor API, also used by the deterministic capture harness.
 * Returns the previous visibility; does not change position or text. */
uint8_t lcd_cursor(uint8_t visible)
{
 uint8_t old=console_cursor;
 cell(console_row,console_col,0);console_cursor=!!visible;
 if(console_cursor)cell(console_row,console_col,1);
 return old;
}
static void redraw(void)
{
 uint8_t r,c;
 memset(fb,0,sizeof(fb));
 for(r=0;r<console_rows;r++)for(c=0;c<console_cols;c++)cell(r,c,0);
 flush(0,263,0,63);
}
uint8_t lcd_font(uint8_t mode)
{
 if(mode>3)return 0;
 console_mode=mode;width=mode==1?5:mode==2?4:mode==3?12:6;
 height=mode==1?7:mode==2?6:mode==3?16:8;
 console_cols=264U/width;console_rows=64U/height;
 console_row=console_col=escape=wrap=0;
 memset(cells,' ',sizeof(cells));memset(fb,0,sizeof(fb));flush(0,263,0,63);
 return 1;
}
void lcd_init(void)
{
 uint8_t chip;
 for(chip=0;chip<2;chip++) {
  command(chip,0xe2);command(chip,0xa0);command(chip,0xc0);
  command(chip,0x40);command(chip,0xa6);command(chip,0xa4);
  command(chip,0xa2);command(chip,0x2f);command(chip,0xaf);
 }
 console_cursor=0;
 lcd_font(R32(0x47ff00)==0x4e464e54UL?R8(0x47ff04):0);
}
static void newline(void)
{
 console_col=wrap=0;
 if(console_row+1<console_rows)console_row++;
 else {
  memcpy(cells,cells+console_cols,(console_rows-1)*console_cols);
  memset(cells+(console_rows-1)*console_cols,' ',console_cols);redraw();
 }
}
static void erase(uint16_t end)
{
 uint16_t i;
 for(i=console_row*console_cols+console_col;i<end;i++) {
  cells[i]=' ';cell(i/(unsigned)console_cols,i%(unsigned)console_cols,0);
 }
}
void lcd_putc(uint8_t c)
{
 uint8_t visible=lcd_cursor(0);
 if(escape==2){address_row=c>=32?c-32:0;escape=3;goto done;}
 if(escape==3){
  console_row=address_row<console_rows?address_row:console_rows-1;
  console_col=c>=32?c-32:0;if(console_col>=console_cols)console_col=console_cols-1;
  escape=0;goto done;
 }
 if(escape==1){
  escape=0;
  switch(c){
   case 'Y':escape=2;break;
   case 'H':console_row=console_col=0;break;
   case 'E':console_row=console_col=0;erase(console_rows*console_cols);break;
   case 'K':erase((console_row+1)*console_cols);break;
   case 'J':erase(console_rows*console_cols);break;
   case 'A':if(console_row)console_row--;break;
   case 'B':if(console_row+1<console_rows)console_row++;break;
   case 'C':if(console_col+1<console_cols)console_col++;break;
   case 'D':if(console_col)console_col--;break;
   case 'e':visible=1;break;
   case 'f':visible=0;break;
  }
  goto done;
 }
 if(c==27){escape=1;wrap=0;goto done;}
 if(c=='\r'){console_col=wrap=0;goto done;}
 if(c=='\n'){newline();goto done;}
 if(c=='\b'){wrap=0;if(console_col)console_col--;goto done;}
 if(c<32)goto done;
 if(wrap)newline();
 cells[(uint16_t)console_row*console_cols+console_col]=c;cell(console_row,console_col,0);
 if(console_col+1==console_cols)wrap=1;else console_col++;
done:
 lcd_cursor(visible);
}
