#!/usr/bin/env python3
"""Reuse the upstream 68000 userspace, adding stock mode and stty."""
import os,subprocess,sys
from common import *

def link(name,sources,nostdio=False):
    env={**os.environ,'FUZIX_ROOT':str(UP),'CROSS_COMPILE':PREFIX}
    objects=[]
    for i,source in enumerate(sources):
        obj=OUT/(name+str(i)+'.o');objects.append(obj)
        run(PREFIX+'gcc','-m68000','-msoft-float','-Os','-fno-builtin','-fno-pic','-fno-pie',
            '-I'+str(UP/'Library/include'),'-I'+str(UP/'Library/include/68000'),
            '-I'+str(UP/'Applications/ue'),'-c',source,'-o',obj)
    libgcc=subprocess.check_output([PREFIX+'gcc','-m68000','-print-libgcc-file-name'],text=True).strip()
    run(UP/'Library/link/ld68k',UP/('Library/libs/crt0nostdio_68000.o' if nostdio else 'Library/libs/crt0_68000.o'),
        *objects,'-o',OUT/name,'-L'+str(UP/'Library/libs'),'-lc68000',libgcc,'--emit-relocs','-T',UP/'Library/elf2flt.ld',env=env)

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    run(sys.executable,BASE/'src/userspace.py',env={**os.environ,'ALPHASMART_FUZIX_TARGET':'neo'})
    env={**os.environ,'FUZIX_ROOT':str(UP),'CROSS_COMPILE':PREFIX}
    run('make','-C',UP/'Applications/util','-f','Makefile.68000','USERCPU=68000','CROSS_COMPILE='+PREFIX,'mode','stty','-j2',env=env)
    source=(BASE/'src/init-shell.c').read_text().replace('AS3000','NEO').replace('TERM=dumb','TERM=vt52')
    (OUT/'init.c').write_text(source);link('init',[OUT/'init.c'])
    # Share the reviewed AS3000 ue adapters; shorten messages for 22-column mode.
    source=(BUILD/'editor/ue.c').read_text().replace('Cannot save: read-only flash. Press key.','Read-only. Press key.')
    (OUT/'ue.c').write_text(source)
    link('ue',[OUT/'ue.c',BASE/'src/editor-input.c',BASE/'src/editor-terminal.c',BASE/'src/editor-display.c'],True)
if __name__=='__main__':main()
