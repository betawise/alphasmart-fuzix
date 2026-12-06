#!/usr/bin/env python3
"""Construct private emulator flash only. Never programs a device."""
from pathlib import Path
import argparse, hashlib, json, subprocess, zlib
from build import BASE, UP, run, BUILD

from project import WS
FIRMWARE=WS/'Ghidra/Alphasmart 3000/SmartApplets'

def stock():
    small=(FIRMWARE/'SMALLOS3KROM.OS3KOS').read_bytes()
    system=(FIRMWARE/'OS3KROM.OS3KOS').read_bytes()
    assert hashlib.sha256(small).hexdigest()=='479adbe2f873da053046a749f95d2c86eeada23df442237a613b09e9780fd874'
    assert hashlib.sha256(system).hexdigest()=='732dca63399d883071ce41cc07ad352fa19c506b7b8c307ace16d5c53e6f8708'
    f=bytearray(b'\xff'*0x100000)
    f[:len(small)]=small
    f[0x4000:0x7bf0]=system[0x40000:0x43bf0]
    f[0xc0000:]=system[:0x40000]
    return f

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--shell',action='store_true');ap.add_argument('--root-only',action='store_true',help='build only the redistributable FUZIX filesystem; no vendor firmware');args=ap.parse_args()
    b=BUILD
    run('m68k-linux-gnu-as','-m68000',BASE/'src/init.S','-o',b/'init.o')
    run('m68k-linux-gnu-ld','--emit-relocs','-T',UP/'Library/elf2flt.ld',b/'init.o','-o',b/'init.elf')
    run(UP/'Standalone/elf2aout','-s','8192','-o',b/'init',b/'init.elf')
    fs=b/'root.img'
    fs.write_bytes(bytes(0xa0000))
    run(UP/'Standalone/mkfs','-X',fs,'32','1280')
    commands=f'mkdir dev\nmknod dev/tty1 020666 513\nbget {b}/init init\nchmod 0755 init\nls\nquit\n'
    if args.shell:
        commands=f'mkdir dev\nmknod dev/tty1 020666 513\nmkdir bin\nbget {b}/init-shell init\nchmod 0755 init\ncd bin\nbget {UP}/Applications/V7/cmd/sh/sh sh\nchmod 0755 sh\n'
        for name in ['echo','cat','ls']:
            commands+=f'bget {UP}/Applications/util/{name} {name}\nchmod 0755 {name}\n'
        commands+=f'bget {b}/editor/ue ue\nchmod 0755 ue\n'
        (b/'probe.txt').write_text('AS3000 FLASH ROOT FILE OK\n')
        (b/'demo.txt').write_text('AlphaSmart FUZIX editor\nType to edit this text.\nArrow keys move the cursor.\nCtrl-Q quits; Ctrl-W tries saving.\n')
        commands+=f'cd /\nmkdir etc\ncd etc\nbget {b}/probe.txt probe\nbget {b}/demo.txt demo\nquit\n'
    done=subprocess.run([str(UP/'Standalone/ucp'),str(fs)],input=commands,text=True,capture_output=True,check=True)
    print(done.stdout,end='');assert not done.stderr,done.stderr
    # Match upstream image preparation: check all passes and rebuild free lists.
    checked=subprocess.run([str(UP/'Standalone/fsck'),'-y',str(fs)],text=True,capture_output=True)
    assert checked.returncode in (0,1),checked.stdout+checked.stderr
    assert checked.stdout.count('?')==2 and 'Done.' in checked.stdout,checked.stdout
    assert not checked.stderr,checked.stderr
    verify=b/'verify';verify.mkdir(exist_ok=True)
    for folder,name,reference in ([('/', 'init',b/'init-shell'),('/bin','sh',UP/'Applications/V7/cmd/sh/sh'),('/etc','probe',b/'probe.txt')] if args.shell else [('/','init',b/'init')]):
        run(UP/'Standalone/ucp',fs,input=f'cd {folder}\nbput {name}\nquit\n',text=True,cwd=verify)
        assert (verify/name).read_bytes()==reference.read_bytes(),name
    if args.root_only:
        print('ROOT ONLY: verified FUZIX filesystem; no vendor firmware read')
        return
    kernel=(b/'kernel.bin').read_bytes()
    assert len(kernel)<=0x20000
    run('m68k-linux-gnu-gcc','-m68000','-Os','-ffreestanding','-fno-pic','-fno-pie',
        '-fno-stack-protector','-fno-builtin','-nostdlib','-c',
        '-DKERNEL_SIZE='+str(len(kernel)),'-DKERNEL_CRC='+str(zlib.crc32(kernel))+'UL',
        BASE/'src/validator.c','-o',b/'validator.o')
    run('m68k-linux-gnu-ld','-Ttext=0x4e0000','-e','validate_kernel',b/'validator.o','-o',b/'validator.elf')
    run('m68k-linux-gnu-objcopy','-O','binary','-j','.text',b/'validator.elf',b/'validator.bin')
    f=stock()
    f[0x20000:]=b'\xff'*0xe0000
    f[0x20000:0x20000+len(kernel)]=kernel
    f[0x40000:0xe0000]=fs.read_bytes()
    validator=(b/'validator.bin').read_bytes()
    f[0xe0000:0xe0000+len(validator)]=validator
    system=(FIRMWARE/'OS3KROM.OS3KOS').read_bytes()
    f[0xfff80:]=system[0x3ff80:0x40000]
    f[0xfff80:0xfff92]=bytes.fromhex('4ef900420000'+'4e71'*6)
    f[0xfff92:0xfff98]=bytes.fromhex('4ef900420000')
    # Main entry masks interrupts, resets SP in crt0; validator returns D0.B.
    f[0xfff98:0xfffa2]=bytes.fromhex('4ef9004200004e714e71')
    f[0xfffa2:0xfffa8]=bytes.fromhex('4ef9004e0000')
    assert f[:0x20000]==stock()[:0x20000]
    (b/'flash.bin').write_bytes(f)
    print('FLASH layout: first 128KiB preserved; kernel 128KiB; root 640KiB; trailer/validator 128KiB')

if __name__=='__main__': main()
