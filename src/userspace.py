#!/usr/bin/env python3
"""Build the upstream shell and a deliberately small userspace."""
import argparse, os
from build import BASE, UP, run, BUILD

def main():
    p=argparse.ArgumentParser();p.add_argument('--preliminary-linux-compiler',action='store_true');a=p.parse_args()
    run('make','-C',UP/'Standalone','-j2')
    prefix='m68k-linux-gnu-' if a.preliminary_linux_compiler else os.environ.get('M68K_ELF_PREFIX',str(BASE/'toolchain/install/bin/m68k-elf-'))
    env={**os.environ,'FUZIX_ROOT':str(UP),'CROSS_COMPILE':prefix}
    libs=UP/'Library/libs'
    stamp=BUILD/'userspace-compiler'
    if not stamp.exists() or stamp.read_text()!=prefix:
        run('make','-C',libs,'-f','Makefile.68000','clean',env=env)
        for app in [UP/'Applications/V7/cmd/sh',UP/'Applications/util']:
            run('make','-C',app,'-f','Makefile.68000','USERCPU=68000','CROSS_COMPILE='+prefix,'clean',env=env)
        stamp.write_text(prefix)
    run('make','-C',libs,'-f','Makefile.68000','CROSS_COMPILE='+prefix,'-j2',env=env)
    sh=UP/'Applications/V7/cmd/sh'
    run('make','-C',sh,'-f','Makefile.68000','USERCPU=68000','CROSS_COMPILE='+prefix,'sh','-j2',env=env)
    util=UP/'Applications/util'
    run('make','-C',util,'-f','Makefile.68000','USERCPU=68000','CROSS_COMPILE='+prefix,'echo','cat','ls','-j2',env=env)
    b=BUILD
    run(prefix+'gcc','-m68000','-msoft-float','-Os','-fno-builtin','-fno-pic','-fno-pie',
        '-I'+str(UP/'Library/include'),'-I'+str(UP/'Library/include/68000'),
        '-c',BASE/'src/init-shell.c','-o',b/'init-shell.o')
    libgcc=__import__('subprocess').check_output([prefix+'gcc','-m68000','-print-libgcc-file-name'],text=True).strip()
    run(UP/'Library/link/ld68k',libs/'crt0_68000.o',b/'init-shell.o','-o',b/'init-shell',
        '-L'+str(libs),'-lc68000',libgcc,'--emit-relocs','-T',UP/'Library/elf2flt.ld',env=env)
    run(__import__('sys').executable,BASE/'src/editor.py')
    print('Minimal userspace sizes:')
    for f in [b/'init-shell',sh/'sh',util/'echo',util/'cat',util/'ls']:
        print(f.name,f.stat().st_size)

if __name__=='__main__':main()
