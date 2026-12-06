/* FUZIX/VT52 output backend for the AS3000 40x4 text terminal. */
#include <unistd.h>
#include "ue.h"
extern COORD outxy;
void gotoxy(int x,int y)
{
 unsigned char s[4]={27,'Y',y+31,x+31};
 write(1,s,4);outxy.X=x;outxy.Y=y;
}
void clrtoeol(void){write(1,"\x1bK",2);}
void clrtoeos(void){write(1,"\x1bJ",2);}
void tty_init(void){write(1,"\x1b" "e",2);}
