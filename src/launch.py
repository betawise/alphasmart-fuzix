#!/usr/bin/env python3
"""Launch the interactive shell on fresh private emulator flash and RAM."""
from project import BUILD
import argparse, hashlib, json, shlex, shutil, subprocess, sys, tempfile
from pathlib import Path
from project import BASE, WS
from fixtures import AS_FIRMWARE as FIRMWARE, as3000_flash as fixture

def build_image():
    b=BUILD;b.mkdir(parents=True,exist_ok=True)
    source_hash=hashlib.sha256()
    for p in sorted(p for name in ['src','neo','platforms','patches','tests'] for p in (BASE/name).rglob('*')):
        if p.is_file() and '__pycache__' not in p.parts:source_hash.update(p.read_bytes())
    source_hash=source_hash.hexdigest()
    marker=b/'interactive-image.ready'
    if marker.exists() and (b/'fuzix.rom').exists():
        try:
            old=json.loads(marker.read_text())
            if old=={'source':source_hash,'image':hashlib.sha256((b/'fuzix.rom').read_bytes()).hexdigest()}:return
        except ValueError:pass
    from prepare import prepare as prepare_source
    prepare_source('as3000')
    steps=[['make','-C',str(__import__('project').UP/'Standalone'),'-j2']]
    steps += [[sys.executable,str(BASE/'src'/name),*args] for name,args in
              [('build.py',[]),('userspace.py',[]),('image.py',['--shell'])]]
    for step in steps:
        result=subprocess.run(step,capture_output=True,text=True)
        if result.returncode:
            sys.stderr.write(result.stdout+result.stderr)
            raise RuntimeError('image build failed')
    marker.write_text(json.dumps({'source':source_hash,'image':hashlib.sha256((b/'fuzix.rom').read_bytes()).hexdigest()}))

def prepare(out):
    out.mkdir(parents=True,exist_ok=False)
    nv=out/'nvram/asma3k';nv.mkdir(parents=True)
    rom=out/'roms/asma3k';rom.mkdir(parents=True)
    for source,dest in [('SMALLOS3KROM.OS3KOS','smallos3krom.os3kos'),
                        ('OS3KROM.OS3KOS','os3krom.os3kos')]:
        shutil.copyfile(FIRMWARE/source,rom/dest)
    flash=fixture()
    assert len(flash)==0x100000
    flash[0::2],flash[1::2]=flash[1::2],flash[0::2]
    (nv/'flash').write_bytes(flash)
    return [str(WS/'mame-usb/asma3k'),'asma3k',
            '-rompath',str(out/'roms')+';'+str(WS/'mame/roms'),
            '-nvram_directory',str(out/'nvram'),'-cfg_directory',str(out/'cfg'),
            '-window','-nomaximize','-sound','none','-skip_gameinfo']

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--prepare-only',type=Path,metavar='NEW_DIRECTORY',
                   help='prepare disposable media and print a raw MAME command')
    p.add_argument('--build-only',action='store_true')
    a=p.parse_args();build_image()
    if a.build_only:return
    if a.prepare_only:
        print(shlex.join(prepare(a.prepare_only.resolve())));return
    with tempfile.TemporaryDirectory(prefix='os-fuzix-interactive-')as tmp:
        out=Path(tmp)/'session'
        command=prepare(out)
        print('Starting AS3000 FUZIX shell; close MAME to end this disposable session.',flush=True)
        subprocess.run(command,cwd=out,check=True)

if __name__=='__main__':main()
