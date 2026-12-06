/* Minimal independent user-mode acceptance program. No libc, no ROM calls. */
.text
.globl _start
_start:
 lea -32(%sp),%sp
 moveq #1,%d0
 lea tty(%pc),%a0
 move.l %a0,%d1
 moveq #2,%d2
 move.l %d2,%a0
 suba.l %a1,%a1
 trap #12
 tst.w %d1
 bne fail
 move.l %d0,%d4
 moveq #18,%d0
 trap #12
 cmpi.l #1,%d0
 bne fail
 moveq #8,%d0
 move.l %d4,%d1
 lea greeting(%pc),%a0
 move.l #greeting_end-greeting,%a1
 trap #12
loop:
 moveq #7,%d0
 move.l %d4,%d1
 move.l %sp,%a0
 moveq #16,%d2
 move.l %d2,%a1
 trap #12
 cmpi.l #2,%d0
 bne fail
 cmpi.b #97,(%sp)
 bne fail
 cmpi.b #10,1(%sp)
 bne fail
 moveq #8,%d0
 move.l %d4,%d1
 lea roundtrip(%pc),%a0
 move.l #roundtrip_end-roundtrip,%a1
 trap #12
idle:
 moveq #37,%d0
 moveq #0,%d1
 trap #12
 bra idle

fail:
 bra fail
tty: .asciz "/dev/tty1"
greeting: .ascii "AS3000 FUZIX USERMODE PID1 OK\n"
greeting_end:
roundtrip: .ascii "AS3000 NATIVE KEY READ PASS\n"
roundtrip_end:
.balign 4
.data
.long 0
.bss
.space 16
