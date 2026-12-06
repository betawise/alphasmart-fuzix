/* Narrow-screen redraw adapter. Address each row explicitly: filling column
 * 40 must not erase that cell or emit an extra scrolling newline. The editor's
 * buffer, editing commands, and undo logic remain upstream ue.
 */
#include <unistd.h>
#include "ue.h"
extern char buf[];
extern char *curp,*page,*epage,*etxt;
extern int row,col;
extern char *prevline(char *);
extern void put1(char);
void display(void)
{
 char *p;
 int y,x,n,found=0,retry=0;
 if(!page||curp<page)page=prevline(curp);
 if(!epage||epage<=curp){
  page=curp;n=ROWS-1;
  while(n--&&page>buf)page=prevline(page-1);
 }
redraw:
 p=page;found=0;
 for(y=0;y<ROWS;y++){
  gotoxy(1,y+1);x=0;
  while(x<COLS&&p<etxt&&*p!='\n'){
   if(p==curp){row=y;col=x;found=1;}
   if(*p=='\t'){
    n=4-(x&3);while(n--&&x<COLS){put1(' ');x++;}
   }else if(*p!='\r'){put1(*p);x++;}
   p++;
  }
  if(p==curp&&p==etxt&&x<COLS){row=y;col=x;found=1;}
  if(p<etxt&&*p=='\n'){
   if(p==curp){row=y;col=x<COLS?x:COLS-1;found=1;}
   p++;
  }
  if(x<COLS)clrtoeol();
 }
 epage=p;

 if(!found&&!retry){page=curp;retry=1;goto redraw;}
 if(!found){row=col=0;}
 gotoxy(1,ROWS+1);clrtoeos();
 gotoxy(col+1,row+1);
}
