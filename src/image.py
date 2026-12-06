#!/usr/bin/env python3
"""Build a firmware-free replacement ROM; never programs a device."""
from pathlib import Path
import argparse, hashlib, json, subprocess, zlib, os
from build import BASE, UP, run, BUILD

from rom import write_rom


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
    prefix=os.environ.get('M68K_ELF_PREFIX',str(BASE/'toolchain/install/bin/m68k-elf-'))
    run(prefix+'gcc','-m68000','-Os','-ffreestanding','-fno-pic','-fno-pie',
        '-fno-stack-protector','-fno-builtin','-nostdlib','-c',
        '-DKERNEL_SIZE='+str(len(kernel)),'-DKERNEL_CRC='+str(zlib.crc32(kernel))+'UL',
        BASE/'src/validator.c','-o',b/'validator.o')
    run(prefix+'ld','-Ttext=0x4e0000','-e','validate_kernel',b/'validator.o','-o',b/'validator.elf')
    run(prefix+'objcopy','-O','binary','-j','.text',b/'validator.elf',b/'validator.bin')
    entry=next(int(line.split()[0],16) for line in subprocess.check_output([prefix+'nm',str(b/'validator.elf')],text=True).splitlines() if line.endswith(' validate_kernel'))
    write_rom(b,'as3000',kernel,fs.read_bytes(),(b/'validator.bin').read_bytes(),entry)

if __name__=='__main__': main()
