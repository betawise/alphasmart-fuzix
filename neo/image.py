#!/usr/bin/env python3
"""Assemble a 2 MiB Neo image with unchanged SmallROM and vendor ABI stubs."""
import argparse,hashlib,struct,subprocess,zlib
from common import *

def stock():
    small=(FW/'smallos3kneorom.os3kos').read_bytes();system=(FW/'os3kneorom.os3kos').read_bytes()
    assert hashlib.sha256(small).hexdigest()=='6402c40878ba28747642ce474361b1596555b2a1f137db79c7ea8bb5b35a9523'
    assert hashlib.sha256(system).hexdigest()=='32fe55bb50c1b58326bd303f14973b8402ddf8bf6662b210e4d5e9f931c7e6c0'
    f=bytearray(b'\xff'*0x200000);f[:len(small)]=small;src=0
    for pos in range(0x50,0x70,8):
        addr,size=struct.unpack_from('>II',system,pos)
        if not addr and not size:break
        size=(size+1023)&~1023;off=addr-0x400000
        assert 0<=off<=len(f)-size and src+size<=len(system)
        f[off:off+size]=system[src:src+size];src+=size
    return f

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--font',choices=MODES,default='medium');ap.add_argument('--root-only',action='store_true',help='build only the redistributable FUZIX filesystem; no vendor firmware');a=ap.parse_args()
    run('make','-C',UP/'Standalone','-j2')
    fs=OUT/'root.img';fs.write_bytes(bytes(0x160000))
    run(UP/'Standalone/mkfs','-X',fs,'64','2816')
    commands='mkdir dev\nmknod dev/tty1 020666 513\n'
    commands+=f'bget {OUT}/init init\nchmod 0755 init\nmkdir bin\ncd bin\n'
    programs={'sh':UP/'Applications/V7/cmd/sh/sh','ue':OUT/'ue'}
    programs.update({n:UP/'Applications/util'/n for n in ['echo','cat','ls','mode','stty']})
    for n,p in programs.items():commands+=f'bget {p} {n}\nchmod 0755 {n}\n'
    (OUT/'demo.txt').write_text('Neo FUZIX editor\nType to edit text.\nArrows move cursor.\nCtrl-Q quits.\nCtrl-W tries saving.\nSixth line.\nSeventh line.\nEighth line.\nNinth line.\nTenth line.\n')
    (OUT/'probe.txt').write_text('NEO FLASH ROOT FILE OK\n')
    commands+=f'cd /\nmkdir etc\ncd etc\nbget {OUT}/demo.txt demo\nbget {OUT}/probe.txt probe\nquit\n'
    result=subprocess.run([str(UP/'Standalone/ucp'),str(fs)],input=commands,text=True,capture_output=True,check=True)
    assert not result.stderr,result.stderr
    checked=subprocess.run([str(UP/'Standalone/fsck'),'-y',str(fs)],text=True,capture_output=True)
    assert checked.returncode in (0,1) and 'Done.' in checked.stdout and not checked.stderr,checked.stdout+checked.stderr
    verify=OUT/'verify';verify.mkdir(exist_ok=True)
    for directory,name,source in [('/', 'init',OUT/'init'),('/etc','demo',OUT/'demo.txt')]+[('/bin',n,p) for n,p in programs.items()]:
        result=subprocess.run([str(UP/'Standalone/ucp'),str(fs)],input=f'cd {directory}\nbput {name}\nquit\n',text=True,cwd=verify,capture_output=True,check=True)
        assert not result.stderr,result.stderr
        assert (verify/name).read_bytes()==source.read_bytes(),name
    if a.root_only:
        print('ROOT ONLY: verified FUZIX filesystem; no vendor firmware read')
        return
    config=struct.pack('>IB11x',0x4e464e54,list(MODES).index(a.font))
    kernel=(OUT/'kernel.bin').read_bytes();assert len(kernel)<=0x20000
    validator='''typedef unsigned long u32;typedef unsigned char u8;
static u32 crc(const volatile u8 *p,u32 n){u32 c=~0UL;while(n--){unsigned i;c^=*p++;for(i=0;i<8;i++)c=(c>>1)^((0UL-(c&1))&0xedb88320UL);}return c^~0UL;}
u32 validate_kernel(void){u32 ok;*(volatile u32*)0x1f00=0x56414c44UL;
ok=crc((void*)0x420000,KERNEL_SIZE)==KERNEL_CRC && crc((void*)0x47ff00,16)==CONFIG_CRC;
*(volatile u32*)0x1f04=ok;return ok;}
'''
    (OUT/'validator.c').write_text(validator)
    run(PREFIX+'gcc','-m68000','-Os','-ffreestanding','-fno-pic','-fno-pie','-fno-stack-protector','-fno-builtin','-nostdlib','-c',
        '-DKERNEL_SIZE='+str(len(kernel)),'-DKERNEL_CRC='+str(zlib.crc32(kernel))+'UL','-DCONFIG_CRC='+str(zlib.crc32(config))+'UL',OUT/'validator.c','-o',OUT/'validator.o')
    # SmallROM is not a C caller: preserve every register except its D0 result.
    (OUT/'validator-entry.S').write_text('.text\n.globl validate_entry\nvalidate_entry:\n movem.l %d1-%d7/%a0-%a6,-(%sp)\n jsr validate_kernel\n movem.l (%sp)+,%d1-%d7/%a0-%a6\n rts\n')
    run(PREFIX+'as','-m68000',OUT/'validator-entry.S','-o',OUT/'validator-entry.o')
    run(PREFIX+'ld','-Ttext=0x5e0000','-e','validate_entry',OUT/'validator-entry.o',OUT/'validator.o','-o',OUT/'validator.elf')
    run(PREFIX+'objcopy','-O','binary','-j','.text',OUT/'validator.elf',OUT/'validator.bin')
    validator_entry=next(int(line.split()[0],16) for line in subprocess.check_output([PREFIX+'nm',str(OUT/'validator.elf')],text=True).splitlines() if line.endswith(' validate_entry'))
    original=stock();f=original[:0x20000]+bytearray(b'\xff'*0x1e0000)
    f[0x20000:0x20000+len(kernel)]=kernel;f[0x80000:0x1e0000]=fs.read_bytes()
    v=(OUT/'validator.bin').read_bytes();assert len(v)<0x10000
    f[0x1e0000:0x1e0000+len(v)]=v;f[0x7ff00:0x7ff10]=config
    # These locations are literal JSR targets inside immutable vendor SmallROM.
    # The code behind each JMP is ours and has an ordinary linked address.
    for addr in [0x44ff80,0x46ff80,0x5fff80]:
        off=addr-0x400000;t=bytearray(original[0x6ff80:0x70000])
        for pos,target in [(0,0x420000),(0x12,0x420000),(0x18,0x420000),(0x22,validator_entry)]:
            t[pos:pos+6]=b'\x4e\xf9'+struct.pack('>I',target)
        f[off:off+128]=t
    assert len(f)==0x200000 and f[:0x20000]==original[:0x20000]
    (OUT/'flash.bin').write_bytes(f)
    print('Neo 2 MiB image; font',a.font,'; first 128 KiB unchanged')
if __name__=='__main__':main()
