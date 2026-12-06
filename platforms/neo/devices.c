/* Flash-resident root, deliberately read-only until NOR translation exists. */
#include <kernel.h>
#include <kdata.h>
#include <devsys.h>
#include <tty.h>

extern int neo_tty_ioctl(uint_fast8_t,uarg_t,char *);
static int flash_open(uint_fast8_t minor, uint16_t flags)
{
 if (minor || (flags & 3) != O_RDONLY) {
  udata.u_error = minor ? ENXIO : EROFS;
  return -1;
 }
 return 0;
}
static int flash_read(uint_fast8_t minor, uint_fast8_t rawflag, uint_fast8_t flag)
{
 uint32_t n, off;
 if (minor) { udata.u_error=ENXIO; return -1; }
 if (rawflag && d_blkoff(9)) return -1;
 n = (uint32_t)udata.u_nblock << 9;
 off = (uint32_t)udata.u_block << 9;
 if (off > 0x160000 || n > 0x160000-off) {
  udata.u_error=EIO; return -1;
 }
 if (rawflag) uput((void *)(0x480000+off),udata.u_dptr,n);
 else memcpy(udata.u_dptr,(void *)(0x480000+off),n);
 return n;
}
static int flash_write(uint_fast8_t minor, uint_fast8_t rawflag, uint_fast8_t flag)
{ udata.u_error=EROFS; return -1; }
struct devsw dev_tab[] = {
 {flash_open,no_close,flash_read,flash_write,no_ioctl},
 {nxio_open,no_close,no_rdwr,no_rdwr,no_ioctl},
 {tty_open,tty_close,tty_read,tty_write,neo_tty_ioctl},
 {no_open,no_close,no_rdwr,no_rdwr,no_ioctl},
 {no_open,no_close,sys_read,sys_write,sys_ioctl}
};
bool validdev(uint16_t dev) { return dev < sizeof(dev_tab)/sizeof(dev_tab[0])*256; }
void device_init(void) {}
