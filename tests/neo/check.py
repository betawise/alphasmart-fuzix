#!/usr/bin/env python3
"""Deterministic Neo acceptance; native keys, real CPU, exact LCD pixels."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'neo'))
import argparse,inspect,importlib.util,json,os,subprocess,tempfile
from common import *
from launch import build_image,prepare

# Independent parser/rasterizer from the canonical font tooling, not kernel tables.
sys.path.insert(0,str(BASE/'tests/neo/support'))
from fontgen import load_bdf,read_unicode_source
sys.path.insert(0,str(BASE/'tests/neo/support'))
from neo_reader import lcd_frames,decode
from PIL import Image

DEMO=['Neo FUZIX editor','Type to edit text.','Arrows move cursor.','Ctrl-Q quits.','Ctrl-W tries saving.','Sixth line.','Seventh line.','Eighth line.','Ninth line.','Tenth line.']

def bitmap(mode,lines,cursor=None):
    width,height=MODES[list(MODES)[mode]];smallmode=mode if mode<3 else 0
    name=['6x8','5x7','4x6'][smallmode]
    if smallmode==0:glyphs,ascent,_=load_bdf(BASE/'neo/fonts'/f'{name}.bdf')
    else:
        info,glyphs=read_unicode_source(BASE/'neo/fonts'/f'{name}.bdf',range(32,127));ascent=int(info['FONT_ASCENT'])
    canvas=Image.new('1',(264,64))
    for row,line in enumerate(lines):
        assert len(line)<=264//width and row<64//height,(mode,lines)
        for col,ch in enumerate(line):
            cell=Image.new('1',MODES[list(MODES)[smallmode]])
            if smallmode==0:
                _,(left,top,right,bottom),rect,im=glyphs[ord(ch)]
                cell.paste(im.crop(rect),(left,top+ascent))
            else:
                for x,y in glyphs[ord(ch)]['points']:cell.putpixel((x,y+ascent),1)
            if mode==3:cell=cell.resize((width,height),Image.Resampling.NEAREST)
            canvas.paste(cell,(col*width,row*height))
    if cursor:
        row,col=cursor
        for x in range(col*width,(col+1)*width):canvas.putpixel((x,(row+1)*height-1),1)
    return canvas.tobytes()

def bootlines(mode):
    w,h=MODES[list(MODES)[mode]];cols=264//w;rows=64//h
    symbols=json.loads((OUT/'symbols.json').read_text());mem=(0x7c000-symbols['__end'])//1024
    lines=['Copyright (c) 2014-2025 Alan Cox <alan@etchedpixels.co.uk>','Devboot','Motorola 68000 processor detected.',f'512KiB total RAM, {mem}KiB available to processes (8 processes max)',
           'Enabling interrupts ... ok.','Mounting root fs (root_dev=0, ro): OK','Starting /init','NEO ROFS ERRNO PASS','NEO SHELL INIT','NEO# ']
    return [s[i:i+cols] for s in lines for i in range(0,len(s),cols)][-rows:]

def plans(bootmode,full):
    plan=[]
    def add(name,mode,lines,row,col,cursor=0,input='',tail=None):
        plan.append(dict(name=name,mode=mode,lines=lines,row=row,col=col,cursor=cursor,input=list(input) if isinstance(input,str) else input,
                         tail=tail,pixels=bitmap(mode,lines),visible=bitmap(mode,lines,(row,col) if cursor else None)))
    lines=bootlines(bootmode);add('cold boot',bootmode,lines,len(lines)-1,5,tail='NEO# ')
    if not full:return plan
    for mode in [1,2,3,0]:
        command=f'mode -s {mode}\r' if mode in [1,3] else f'stty rows {64//MODES[list(MODES)[mode]][1]} cols {264//MODES[list(MODES)[mode]][0]}\r'
        add('standard mode/stty resize '+str(mode),mode,['NEO# '],0,5,input=command,tail='NEO# ')
    add('external cat',0,['NEO# cat /etc/probe','NEO FLASH ROOT FILE OK','NEO# '],2,5,input='cat /etc/probe\r',tail='NEO FLASH ROOT FILE OK\r\nNEO# ')
    for mode in range(4):
        add('select editor font '+str(mode),mode,['NEO# '],0,5,input=f'mode -s {(mode+1)%4}\rmode -s {mode}\r',tail='NEO# ')
        rows=64//MODES[list(MODES)[mode]][1]-1
        lines=DEMO[:rows]
        add('editor opens '+str(mode),mode,lines,0,0,1,'ue /etc/demo\r')
        changed=['X'+DEMO[0]]+DEMO[1:]
        add('insert '+str(mode),mode,changed[:rows],0,1,1,'X')
        add('arrow '+str(mode),mode,changed[:rows],0,2,1,['RIGHT'])
        changed[0]='Xeo FUZIX editor'
        add('backspace '+str(mode),mode,changed[:rows],0,1,1,'\b')
        add('bounded Escape '+str(mode),mode,changed[:rows],0,0,1,['ESC'])
        add('save refusal '+str(mode),mode,changed[:rows]+['Read-only. Press key.'],rows,21,1,'\x17')
        add('dismiss '+str(mode),mode,changed[:rows],0,0,1,' ')
        add('scroll '+str(mode),mode,changed[1:rows+1],rows-1,0,1,['DOWN']*rows)
        add('scroll back '+str(mode),mode,changed[:rows],0,0,1,['UP']*rows)
        # Editor restores cooked termios and disables the cursor; verify prompt
        # by an ensuing mode change and cat, independent of residual editor rows.
        add('quit and shell '+str(mode),mode,['NEO# '],0,5,input='\x11'+f'mode -s {(mode+1)%4}\rmode -s {mode}\r',tail='NEO# ')
    return plan

def lua(value):
    if value is None:return 'nil'
    if isinstance(value,bool):return str(value).lower()
    if isinstance(value,bytes):return '"'+''.join('\\%03d'%b for b in value)+'"'
    if isinstance(value,str):return '"'+''.join('\\%03d'%b for b in value.encode())+'"'
    if isinstance(value,(int,float)):return str(value)
    if isinstance(value,list):return '{'+','.join(map(lua,value))+'}'
    return '{'+','.join('['+lua(k)+']='+lua(v) for k,v in value.items())+'}'

def keymap():
    # Host wiring from independent MAME ROW fields. No port keyboard tables read.
    sys.path.insert(0,str(BASE/'tests/as3000'))
    from keys import keymap as as3000_keys
    keys=as3000_keys()
    for c,col,bit in [('0',3,5),('1',12,5),('2',11,5),('3',10,5),('4',13,5),('5',13,4),('6',15,4),('7',15,5),('8',0,5),('9',2,5)]:keys[c]=dict(col=col,mask=1<<bit)
    for c,col,mask in [('RIGHT',6,128),('DOWN',5,2),('UP',7,128),('ESC',4,128)]:keys[c]=dict(col=col,mask=mask)
    # Correct AS3000 fixture's underscore coordinate for the Neo plus/equals key.
    keys['_']=dict(col=3,mask=16,shift=True)
    return keys

def execute(out,font='medium',full=True,case='boot'):
    command=prepare(out,case);before=(out/'nvram/asneo/flashnv').read_bytes()
    mode=list(MODES).index(font);plan=plans(mode,full)
    script='local symbols='+lua(json.loads((OUT/'symbols.json').read_text()))+'\nlocal keys='+lua(keymap())+'\nlocal plan='+lua(plan)+'\nlocal deadline=9000\nlocal lcd_reader='+lua(str(BASE/'tests/neo/support/NeoLCD.lua'))+'\n'
    (out/'check.lua').write_text(script+(BASE/'tests/neo/check.lua').read_text())
    command+=['-video','none','-nothrottle','-autoboot_delay','0','-autoboot_script',str(out/'check.lua'),'-seconds_to_run','160']
    with (out/'mame.log').open('w')as log:
        subprocess.run(command,cwd=out,env={**os.environ,'SDL_VIDEODRIVER':'dummy'},stdout=log,stderr=subprocess.STDOUT,timeout=180,check=True)
    log=(out/'mame.log').read_text(errors='replace');assert 'NEO_PASS' in log and 'NEO_FAIL' not in log and 'LUA ERROR' not in log,log
    for i,t in enumerate(plan,1):
        frames=lcd_frames(out/f'stage-{i}.lcd.json')
        expected=[(b>>(7-bit))&1 for b in t['pixels'] for bit in range(8)]
        assert frames[0]==expected,t['name']
        if t['mode']==0:
            reading=decode(out/f'stage-{i}.lcd.json');assert reading.clean,reading
            assert reading.text=='\n'.join(s.rstrip() for s in (t['lines']+['']*8)[:8]).rstrip(),reading
    assert (out/'nvram/asneo/flashnv').read_bytes()==before,'flash changed'
    print('PASS',font,case,len(plan),'exact text/pixel/cursor states; flash unchanged',flush=True)

def make_image(font):
    result=subprocess.run([sys.executable,str(BASE/'neo/image.py'),'--font',font],capture_output=True,text=True)
    if result.returncode:raise RuntimeError(result.stdout+result.stderr)

def main():
    p=argparse.ArgumentParser();p.add_argument('--no-build',action='store_true');p.add_argument('--output',type=Path)
    p.add_argument('--boot-only',action='store_true');p.add_argument('--font',choices=MODES,default='medium');a=p.parse_args()
    if not a.no_build:build_image(a.font)
    else:make_image(a.font)
    if a.output:execute(a.output.resolve(),font=a.font,full=not a.boot_only)
    else:
        with tempfile.TemporaryDirectory(prefix='fuzix-neo-check-')as tmp:
            root=Path(tmp);execute(root/'session',font=a.font,full=not a.boot_only)
            if not a.boot_only:
                for font in MODES:
                    if font==a.font:continue
                    make_image(font);execute(root/font,font=font,full=False)
                make_image(a.font)
                execute(root/'fallback',font=a.font,full=False,case='missing-primary')
                run(sys.executable,BASE/'tests/neo/check-recovery.py')
        print('PASS all requested Neo checks; disposable media and evidence removed')
if __name__=='__main__':main()
