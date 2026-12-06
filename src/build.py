#!/usr/bin/env python3
"""Build experimental AS3000 FUZIX from the pinned local source checkout."""
from pathlib import Path
import argparse, json, shutil, subprocess, os

from project import BASE, BUILD, UP, TARGET
from prepare import prepare

def run(*args, **kw):
    subprocess.run([str(a) for a in args], check=True, **kw)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--preliminary-linux-compiler', action='store_true')
    a = ap.parse_args()
    prepare(TARGET)
    BUILD.mkdir(parents=True,exist_ok=True)
    prefix = 'm68k-linux-gnu-' if a.preliminary_linux_compiler else os.environ.get('M68K_ELF_PREFIX',str(BASE/'toolchain/install/bin/m68k-elf-'))
    dst = UP/'Kernel/platform/platform-as3000'
    # Local platform files are installed by prepare().
    run('make', '-C', UP/'Kernel', 'TARGET=as3000', 'clean', stdout=subprocess.DEVNULL)
    run('make', '-C', UP/'Kernel', 'TARGET=as3000', 'VERSION=0.5', 'SUBVERSION=as3000',
        'CROSS_COMPILE='+prefix, '-j4')
    run(prefix+'gcc','-m68000','-fno-pic','-fno-pie',
        '-I'+str(UP/'Kernel/cpu-68000'),'-I'+str(dst),'-I'+str(UP/'Kernel/include'),
        '-c',BASE/'src/abi.c','-o',BUILD/'abi.o')
    out = BUILD
    out.mkdir(exist_ok=True)
    for n in ['fuzix.elf', 'fuzix.ld']:
        shutil.copyfile(dst/n, out/n)
    shutil.copyfile(UP/'Kernel/fuzix.bin',out/'kernel.bin')
    symbols = {p[2]:int(p[0],16) for line in subprocess.check_output(
        ['m68k-linux-gnu-nm',str(out/'fuzix.elf')],text=True).splitlines()
        if len(p:=line.split())==3 and p[1].upper()!='U'}
    (out/'symbols.json').write_text(json.dumps(symbols,indent=2)+'\n')
    run('m68k-linux-gnu-size',out/'fuzix.elf')
    print('kernel bytes:',(out/'kernel.bin').stat().st_size,'RAM end:',hex(symbols['__end']))

if __name__=='__main__': main()
