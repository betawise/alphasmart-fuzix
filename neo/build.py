#!/usr/bin/env python3
"""Build the separate Neo kernel; AS3000 artifacts remain separate."""
import json,shutil,subprocess
from common import *
from prepare import prepare

def main():
    prepare('neo')
    OUT.mkdir(parents=True,exist_ok=True)
    dst=UP/'Kernel/platform/platform-asneo'
    # prepare() installs the local platform into the disposable source tree.
    header='/* ASCII fixed fonts; sources and notices in neo/fonts. */\n'
    for name in ['6x8','5x7','4x6']:
        rows=font_rows(BASE/'neo/fonts'/f'{name}.bdf')
        header+='static const unsigned char font_'+name.replace('x','_')+'[]={'+','.join(map(str,rows))+'};\n'
    (dst/'fonts.h').write_text(header)
    run('make','-C',UP/'Kernel','TARGET=asneo','clean',stdout=subprocess.DEVNULL)
    run('make','-C',UP/'Kernel','TARGET=asneo','VERSION=0.5','SUBVERSION=asneo','CROSS_COMPILE='+PREFIX,'-j4')
    (OUT/'abi.c').write_text((BASE/'src/abi.c').read_text())
    run(PREFIX+'gcc','-m68000','-fno-pic','-fno-pie','-I'+str(UP/'Kernel/cpu-68000'),'-I'+str(dst),'-I'+str(UP/'Kernel/include'),'-c',OUT/'abi.c','-o',OUT/'abi.o')
    for name in ['fuzix.elf','fuzix.ld']:shutil.copyfile(dst/name,OUT/name)
    shutil.copyfile(UP/'Kernel/fuzix.bin',OUT/'kernel.bin')
    symbols={p[2]:int(p[0],16) for line in subprocess.check_output([PREFIX+'nm',str(OUT/'fuzix.elf')],text=True).splitlines() if len(p:=line.split())==3 and p[1].upper()!='U'}
    (OUT/'symbols.json').write_text(json.dumps(symbols))
    print('Neo kernel flash:',(OUT/'kernel.bin').stat().st_size,'RAM:',symbols['__end']-0x2000)
if __name__=='__main__':main()
