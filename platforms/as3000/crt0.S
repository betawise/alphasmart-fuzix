/* Entered by the preserved SmallROM through the compatibility trailer. */
#include "../../cpu-68000/kernel-68000.def"
.text
.globl start
.mri 1
start:
 move.l #$46555a58,$1f10
 move.l sp,$1f14
 move.w sr,$1f18
 move.w #$2700,sr
 move.l #$3fff0,sp
 move.l #$ffffff,a0
 move.l #$ffffff,$fffff304
 lea _etext,a0
 lea _data,a1
 lea _edata,a2
copy_data:
 cmp.l a2,a1
 bcc clear_bss
 move.b (a0)+,(a1)+
 bra copy_data
clear_bss:
 lea __bss_start,a0
 lea __end,a1
wipe_loop:
 cmp.l a1,a0
 bcc enter_kernel
 clr.b (a0)+
 bra wipe_loop
enter_kernel:
 move.l #udata_block+UBLOCK_SIZE,sp
 jsr init_early
 jsr init_hardware
 jsr fuzix_main
halt:
 stop #$2700
 bra halt
