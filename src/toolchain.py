#!/usr/bin/env python3
"""Build a private original-68000 ELF GCC from a pinned pristine GNU archive."""
import argparse, hashlib, os, shutil, tarfile
from pathlib import Path
from build import BASE, run

def main():
    p=argparse.ArgumentParser();p.add_argument('archive',type=Path);p.add_argument('--jobs',type=int,default=3);a=p.parse_args()
    assert hashlib.sha256(a.archive.read_bytes()).hexdigest()=='e549cf9cf3594a00e27b6589d4322d70e0720cdd213f39beb4181e06926230ff'
    root=BASE/'toolchain';source=root/'src/gcc-12.2.0'
    if not source.exists():
        (root/'src').mkdir(parents=True,exist_ok=True)
        with tarfile.open(a.archive)as t:t.extractall(root/'src')
    install=root/'install';build=root/'build-gcc-pristine';build.mkdir(parents=True,exist_ok=True)
    bin=install/'bin';bin.mkdir(parents=True,exist_ok=True)
    for name in ['as','ld','ar','objcopy','objdump','nm','ranlib','size','readelf','strip']:
        target=bin/('m68k-elf-'+name)
        if not target.exists():target.symlink_to(shutil.which('m68k-linux-gnu-'+name))
    env={**os.environ,'PATH':str(bin)+os.pathsep+os.environ['PATH']}
    if not (build/'Makefile').exists():
        run(source/'configure','--target=m68k-elf','--prefix='+str(install),
            '--disable-threads','--enable-languages=c','--disable-shared','--without-headers',
            '--disable-libquadmath','--disable-libssp','--disable-libgomp','--disable-libatomic',
            '--disable-multilib','--with-cpu=68000','--with-as=/usr/bin/m68k-linux-gnu-as',
            '--with-ld=/usr/bin/m68k-linux-gnu-ld',cwd=build,env=env)
    run('make','-j'+str(a.jobs),'CFLAGS=-O0','CXXFLAGS=-O0','all-gcc','all-target-libgcc',cwd=build,env=env)
    run('make','install-gcc','install-target-libgcc',cwd=build,env=env)
    for name in ['as','ld','ar','objcopy','objdump','nm','ranlib','size','readelf','strip']:
        target=install/'bin'/('m68k-elf-'+name)
        if not target.exists():target.symlink_to(shutil.which('m68k-linux-gnu-'+name))

if __name__=='__main__':main()
