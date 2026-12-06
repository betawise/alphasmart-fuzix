#!/usr/bin/env python3
"""Build upstream ue with small AS3000 input/output and error-reporting glue."""
import os
from build import BASE, UP, run, BUILD

def main():
    b=BUILD/'editor';b.mkdir(parents=True,exist_ok=True)
    source=(UP/'Applications/ue/ue.c').read_text()
    old='''char
getch()
{
\tread(0, (void*)&ks, 1);
\tif(*ks == 0x1b)read(0, (void*)&ks[1], 5);
\treturn (*ks);
}'''
    assert old in source
    source=source.replace(old,'char getch(void);')
    start=source.index('void\ndisplay(void)\n')
    end=source.index('int main(',start)
    source=source[:start]+'void display(void);\n\n'+source[end:]
    source=source.replace('tcsetattr(0, TCSANOW, &orig);','tcsetattr(0, TCSANOW, &orig);\n\twrite(1,"\\x1b" "f\\r\\n",4);')
    old='''\twrite(i = creat(filename, MODE), buf, (int)(etxt-buf));
\tclose(i);'''
    assert old in source
    source=source.replace(old,'''\ti=creat(filename, MODE);
\tif(i<0){
\t\tgotoxy(1,ROWS);clrtoeol();
\t\twrite(1,"Cannot save: read-only flash. Press key.",38);
\t\tgetch();return;
\t}
\twrite(i,buf,(int)(etxt-buf));close(i);''')
    source=source.replace('\ttty_init();','\tif(ROWS>1)ROWS--; /* Reserve the fourth LCD row for messages. */\n\ttty_init();')
    source=source.replace('gotoxy(1,ROWS);clrtoeol();','gotoxy(1,ROWS+1);clrtoeol();')
    source=source.replace('\"Cannot save: read-only flash. Press key.\",38','\"Cannot save: read-only flash. Press key.\",sizeof(\"Cannot save: read-only flash. Press key.\")-1')
    (b/'ue.c').write_text(source)
    prefix=os.environ.get('M68K_ELF_PREFIX',str(BASE/'toolchain/install/bin/m68k-elf-'))
    env={**os.environ,'FUZIX_ROOT':str(UP),'CROSS_COMPILE':prefix}
    objects=[]
    for source in [b/'ue.c',BASE/'src/editor-input.c',BASE/'src/editor-terminal.c',BASE/'src/editor-display.c']:
        obj=b/(source.stem+'.o');objects.append(obj)
        run(prefix+'gcc','-m68000','-msoft-float','-Os','-fno-builtin','-fno-pic','-fno-pie',
            '-I'+str(UP/'Library/include'),'-I'+str(UP/'Library/include/68000'),
            '-I'+str(UP/'Applications/ue'),'-c',source,'-o',obj)
    libgcc=__import__('subprocess').check_output([prefix+'gcc','-m68000','-print-libgcc-file-name'],text=True).strip()
    run(UP/'Library/link/ld68k',UP/'Library/libs/crt0nostdio_68000.o',*objects,
        '-o',b/'ue','-L'+str(UP/'Library/libs'),'-lc68000',libgcc,
        '--emit-relocs','-T',UP/'Library/elf2flt.ld',env=env)
    print('ue image bytes:',(b/'ue').stat().st_size)

if __name__=='__main__':main()
