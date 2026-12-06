/* Adapt physical ANSI cursor keys to ue's documented editing commands.
 * A lone Escape uses a bounded terminal read rather than blocking for five
 * more bytes, as the old upstream getch implementation does.
 */
#include <termios.h>
#include <unistd.h>
char getch(void)
{
 unsigned char c,d,e;
 struct termios old,t;
 if(read(0,&c,1)!=1)return 0;
 if(c!=27)return c;
 if(tcgetattr(0,&old))return c;
 t=old;t.c_cc[VMIN]=0;t.c_cc[VTIME]=1;
 tcsetattr(0,TCSANOW,&t);
 if(read(0,&d,1)==1&&(d=='['||d=='O')&&read(0,&e,1)==1){
  switch(e){
   case 'A':c=5;break;
   case 'B':c=24;break;
   case 'C':c=4;break;
   case 'D':c=19;break;
   case 'H':c=27;break;
   case 'F':c=29;break;
  }
 }
 tcsetattr(0,TCSANOW,&old);
 return c;
}
