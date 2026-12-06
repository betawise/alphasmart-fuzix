/* Native AS3000 matrix scanner. Key map transcribed from the emulator's
 * independently maintained AS3000 input wiring; timer polling, no ROM calls. */
#include <kernel.h>
#include <tty.h>
#define R8(a) (*(volatile uint8_t *)(a))
#define R32(a) (*(volatile uint32_t *)(a))
static uint8_t previous[16];
static const uint8_t plain[16][8]={
 {93,0,107,105,61,56,44,0},
 {0,0,0,0,0,0,0,0},
 {0,0,108,111,0,57,46,0},
 {91,39,59,112,45,48,0,47},
 {0,0,0,0,0,0,0,0},
 {0,0,0,0,0,0,0,0},
 {0,0,0,0,0,0,0,0},
 {0,0,0,0,0,0,0,0},
 {0,0,0,0,0,0,0,0},
 {8,0,92,0,0,0,13,32},
 {0,0,100,101,0,51,99,0},
 {0,0,115,119,0,50,120,0},
 {9,0,97,113,96,49,122,0},
 {116,103,102,114,53,52,118,98},
 {0,0,0,0,0,0,0,0},
 {121,104,106,117,54,55,109,110},
};
static const uint8_t shifted[16][8]={
 {125,0,75,73,95,42,60,0},
 {0,0,0,0,0,0,0,0},
 {0,0,76,79,0,40,62,0},
 {123,34,58,80,95,41,0,63},
 {0,0,0,0,0,0,0,0},
 {0,0,0,0,0,0,0,0},
 {0,0,0,0,0,0,0,0},
 {0,0,0,0,0,0,0,0},
 {0,0,0,0,0,0,0,0},
 {8,0,124,0,0,0,13,32},
 {0,0,68,69,0,35,67,0},
 {0,0,83,87,0,64,88,0},
 {9,0,65,81,126,33,90,0},
 {84,71,70,82,37,36,86,66},
 {0,0,0,0,0,0,0,0},
 {89,72,74,85,94,38,77,78},
};

static uint8_t scan(uint8_t c)
{
 uint16_t mask=~(1U<<((c-1)&15));
 R8(0xfffff401)=(R8(0xfffff401)&0x80)|(mask&0x7f);
 R8(0x600000)=mask>>8;
 return ~R8(0xfffff419);
}
void keyboard_init(void)
{
 R8(0xfffff403)|=0x7f;R8(0xfffff400)|=0x7f;
 R8(0xfffff402)&=0x80;
 R8(0xfffff41b)=0xff;R8(0xfffff418)=0;R8(0xfffff41a)=0;
}
void keyboard_poll(void)
{
 uint8_t now[16],i,b,ctrl,shift,c;
 for(i=0;i<16;i++){now[i]=scan(i);R8(0x3e010+i)=now[i];}
 ctrl=now[12]&0x80;shift=now[14]&0x41;
 for(i=0;i<16;i++) {
  for(b=0;b<8;b++)if((now[i]&~previous[i])&(1U<<b)) {
   uint8_t arrow=0;
   if(i==7&&b==7)arrow='A';
   if(i==5&&b==1)arrow='B';
   if(i==6&&b==7)arrow='C';
   if(i==5&&b==7)arrow='D';
   if(i==4&&b==3)arrow='H';
   if(i==5&&b==6)arrow='F';
   if(arrow){tty_inproc(1,27);tty_inproc(1,'[');tty_inproc(1,arrow);R32(0x3e008)++;continue;}
   c=shift?shifted[i][b]:plain[i][b];
   if(i==4&&b==7)c=27;
   if(i==6&&b==4)c=13;
   if(ctrl&&c>=0x40&&c<=0x7f)c&=31;
   if(c){R8(0x3e030+(R32(0x3e008)&15))=c;tty_inproc(1,c);R32(0x3e008)++;}
  }
  previous[i]=now[i];
 }
 R8(0xfffff401)|=0x7f;R8(0x600000)=0xff;
}
