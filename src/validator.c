/* Called by stock SmallROM. No RAM globals, firmware calls, or kernel ABI. */
typedef unsigned long u32;
typedef unsigned char u8;
u32 validate_kernel(void)
{
 *(volatile u32 *)0x1f00=0x56414c44UL;
 const volatile u8 *p=(const volatile u8 *)0x420000;
 u32 crc=0xffffffffUL, n=KERNEL_SIZE;
 while(n--) {
  unsigned i;
  crc^=*p++;
  for(i=0;i<8;i++) crc=(crc>>1)^((0UL-(crc&1))&0xedb88320UL);
 }
 crc=(crc^0xffffffffUL)==KERNEL_CRC;
 *(volatile u32 *)0x1f04=crc;
 return crc;
}
