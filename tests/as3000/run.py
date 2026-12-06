#!/usr/bin/env python3
"""Cold boot private flash and fresh RAM; inspect CPU/RAM, never screenshots."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'src'))
from project import BUILD
from pathlib import Path
import argparse, json, os, subprocess, shutil
from project import BASE, WS
from fixtures import AS_FIRMWARE as FIRMWARE, stock_as3000 as stock, as3000_flash as fixture

def execute(case, out, usb_port=None):
    out.mkdir(parents=True,exist_ok=False)
    nv=out/'nvram/asma3k';nv.mkdir(parents=True)
    rom=out/'roms/asma3k';rom.mkdir(parents=True)
    for src,dst in [('SMALLOS3KROM.OS3KOS','smallos3krom.os3kos'),('OS3KROM.OS3KOS','os3krom.os3kos')]:
        shutil.copyfile(FIRMWARE/src,rom/dst)
    f=fixture()
    if case=='missing-trailer': f[0xfff80:]=b'\xff'*128
    if case=='wrong-identity': f[0xfffc6]=ord('X')
    if case=='old-version': f[0xfffc4:0xfffc6]=b'\x03\x00'
    if case=='bad-kernel': f[0x21000]^=1
    if case=='force-recovery': f[0xfffa2:0xfffa8]=bytes.fromhex('60fe4e714e71')
    if case=='false-validator':f[0xfffa2:0xfffa8]=bytes.fromhex('70004e754e71')
    assert f[:0x20000]==stock()[:0x20000]
    f[0::2],f[1::2]=f[1::2],f[0::2]
    (nv/'flash').write_bytes(f)
    symbols=json.loads((BUILD/'symbols.json').read_text())
    script='local case_name='+json.dumps(case)+'\nlocal usb_hold='+str(bool(usb_port)).lower()+'\nlocal symbols={'+','.join(k+'='+str(v) for k,v in symbols.items() if k.isidentifier())+'}\n'+(BASE/('tests/as3000/recovery.lua' if case=='force-recovery' else 'tests/as3000/editor.lua' if case=='editor' else 'tests/as3000/shell.lua' if case=='shell' else 'tests/as3000/probe.lua')).read_text()
    if case in ('shell','editor'):
        from keys import keymap as physical_keymap
        keymap=physical_keymap()
        entries=[]
        for c,k in keymap.items():
            entries.append('[string.char('+str(ord(c))+')]={col='+str(k['col'])+',mask='+str(k['mask'])+',shift='+str(k.get('shift',False)).lower()+',ctrl='+str(k.get('ctrl',False)).lower()+'}')
        script='local keymap={'+','.join(entries)+'}\n'+script
    (out/'probe.lua').write_text(script)
    command=[str(WS/'mame-usb/asma3k'),'asma3k','-rompath',str(out/'roms')+';'+str(WS/'mame/roms'),
        '-nvram_directory',str(out/'nvram'),'-cfg_directory',str(out/'cfg'),
        '-video','none','-sound','none','-nothrottle','-skip_gameinfo',
        '-autoboot_delay','0','-autoboot_script',str(out/'probe.lua'),'-seconds_to_run','35' if case in ('shell','editor') else '12']
    if usb_port:
        command.remove('-nothrottle')
        command[command.index('-seconds_to_run')+1]='70'
        command+=['-usb','socket.127.0.0.1:'+str(usb_port)]
    with (out/'mame.log').open('w')as log:
        subprocess.run(command,cwd=out,env={**os.environ,'SDL_VIDEODRIVER':'dummy'},
            stdout=log,stderr=subprocess.STDOUT,timeout=90,check=True)
    log=(out/'mame.log').read_text()
    assert 'PROBE_COMPLETE' in log and 'LUA ERROR' not in log,log
    expected='EDITOR_PASS' if case=='editor' else 'SHELL_PASS' if case=='shell' else 'RECOVERY_PASS' if case=='force-recovery' else 'ACCEPT_PASS'
    assert expected in log and 'ACCEPT_FAIL' not in log and 'SHELL_FAIL' not in log and 'EDITOR_FAIL' not in log,log
    assert (nv/'flash').read_bytes()==f,'guest changed flash'
    print(case,log)
    if (out/'console.txt').exists(): print((out/'console.txt').read_text())

def main():
    p=argparse.ArgumentParser();p.add_argument('out',type=Path)
    p.add_argument('--usb-port',type=int)
    p.add_argument('--case',default='boot',choices=['boot','missing-trailer','wrong-identity','old-version','bad-kernel','false-validator','force-recovery','shell','editor'])
    a=p.parse_args();execute(a.case,a.out.resolve(),a.usb_port)
if __name__=='__main__':main()
