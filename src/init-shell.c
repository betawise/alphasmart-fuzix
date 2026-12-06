/* Research init: attach the native terminal and enter upstream /bin/sh. */
#include <unistd.h>
#include <fcntl.h>
#include <errno.h>
#define SAY(fd,s) write(fd,s,sizeof(s)-1)
int main(void)
{
 char *argv[]={"sh","-i",0};
 char *env[]={"PATH=/bin","HOME=/","TERM=dumb","PS1=AS3000# ",0};
 int fd=open("/dev/tty1",O_RDWR);
 if(fd!=0) return 1;
 if(dup(0)!=1 || dup(0)!=2) return 2;
 fd=open("/must-not-exist",O_WRONLY|O_CREAT,0600);
 if(fd>=0 || errno!=EROFS) {
  SAY(2,"ROFS ERRNO FAILED\n");
  for(;;) pause();
 }
 SAY(1,"AS3000 ROFS ERRNO PASS\n");
 SAY(1,"AS3000 SHELL INIT\n");
 execve("/bin/sh",argv,env);
 SAY(2,"SHELL EXEC FAILED\n");
 for(;;) pause();
}
