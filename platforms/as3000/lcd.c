/* AS3000 dual HD44780-compatible controllers on DragonBall port C.
 * Port wiring is independently documented in the MAME AS3000 driver.
 */
#include <kernel.h>
#define R8(a) (*(volatile uint8_t *)(a))
static uint8_t cells[160], row, col;
static uint8_t escape, address_row, cursor, wrap;
static uint8_t status(uint8_t chip)
{
 uint8_t a,b,e=chip?0x80:0x40;
 R8(0xfffff410)=0xf0;
 R8(0xfffff411)=0x10;
 R8(0xfffff411)=0x10|e;
 a=R8(0xfffff411)&15;
 R8(0xfffff411)=0x10;
 R8(0xfffff411)=0x10|e;
 b=R8(0xfffff411)&15;
 R8(0xfffff411)=0;
 R8(0xfffff410)=0xff;
 return (a<<4)|b;
}
static void send(uint8_t chip,uint8_t data,uint8_t rs)
{
 uint16_t bound=10000;
 uint8_t e=chip?0x80:0x40,v;
 while((status(chip)&0x80)&&--bound) {}
 if(!bound) { R8(0x3e00c)=1; return; }
 v=(rs?0x20:0)|(data>>4);
 R8(0xfffff411)=v;
 R8(0xfffff411)=v|e;
 R8(0xfffff411)=v;
 v=(rs?0x20:0)|(data&15);
 R8(0xfffff411)=v;
 R8(0xfffff411)=v|e;
 R8(0xfffff411)=v;
 R8(0xfffff411)=0;
}
static void position(void)
{
 if(cursor) { send((row>>1)^1,0x0c,0);send(row>>1,0x0e,0); }
 send(row>>1,0x80|((row&1)?0x40:0)|col,0);
}
static void erase_to(uint8_t end)
{
 uint8_t i;
 for(i=row*40+col;i<end;i++) {
  cells[i]=' ';
  send(i/80,0x80|((i/40&1)?0x40:0)|(i%40),0);
  send(i/80,' ',1);
 }
 position();
}
void lcd_init(void)
{
 uint8_t i;
 R8(0xfffff412)=0;R8(0xfffff410)=0xff;
 for(i=0;i<2;i++) { send(i,0x28,0);send(i,0x0c,0);send(i,6,0);send(i,1,0); }
 memset(cells,' ',sizeof(cells));row=col=escape=cursor=wrap=0;
}
static void newline(void)
{
 uint8_t i;
 col=wrap=0;
 if(row<3)row++;
 else {
  for(i=0;i<120;i++)cells[i]=cells[i+40];
  memset(cells+120,' ',40);
  for(i=0;i<160;i++) {
   if(i%40==0)send(i/80,0x80|((i/40&1)?0x40:0),0);
   send(i/80,cells[i],1);
  }
 }
 position();
}
void lcd_putc(uint8_t c)
{
 /* VT52 cursor addressing, as used by FUZIX's small screen editor. */
 if(escape==2){address_row=c>=32?c-32:0;escape=3;return;}
 if(escape==3){row=address_row<4?address_row:3;col=c>=32?c-32:0;if(col>39)col=39;escape=0;position();return;}
 if(escape==1){
  escape=0;
  switch(c){
   case 'Y':escape=2;return;
   case 'H':row=col=0;break;
   case 'E':row=col=0;erase_to(160);break;
   case 'K':erase_to((row+1)*40);break;
   case 'J':erase_to(160);break;
   case 'A':if(row)row--;break;
   case 'B':if(row<3)row++;break;
   case 'C':if(col<39)col++;break;
   case 'D':if(col)col--;break;
   case 'e':cursor=1;break;
   case 'f':cursor=0;send(0,0x0c,0);send(1,0x0c,0);break;
  }
  position();return;
 }
 if(c==27){escape=1;wrap=0;return;}
 if(c=='\r'){col=wrap=0;position();return;}
 if(c=='\n'){newline();return;}
 if(c=='\b'){wrap=0;if(col)col--;position();return;}
 if(c<' ')return;
 if(wrap)newline();
 cells[row*40+col]=c;position();send(row>>1,c,1);
 if(col==39){wrap=1;position();}else col++;
}
