#!/usr/bin/env python3
"""Launch Neo FUZIX on new private flash/RAM, never a saved session."""
import argparse,hashlib,json,shlex,shutil,subprocess,sys,tempfile
from common import *

def build_image(font='medium'):
    OUT.mkdir(parents=True,exist_ok=True);digest=hashlib.sha256()
    for folder in [BASE/name for name in ['src','neo','platforms','patches','tests']]:
        for p in sorted(folder.rglob('*')):
            if p.is_file() and '__pycache__' not in p.parts:digest.update(p.read_bytes())
    source=digest.hexdigest();marker=OUT/'interactive.ready';flash=OUT/'flash.bin'
    if marker.exists() and flash.exists():
        if json.loads(marker.read_text())==dict(source=source,font=font,image=hashlib.sha256(flash.read_bytes()).hexdigest()):return
    for name,args in [('build.py',[]),('userspace.py',[]),('image.py',['--font',font])]:
        result=subprocess.run([sys.executable,str(BASE/'neo'/name),*args],capture_output=True,text=True)
        if result.returncode:sys.stderr.write(result.stdout+result.stderr);raise RuntimeError('Neo build failed')
    marker.write_text(json.dumps(dict(source=source,font=font,image=hashlib.sha256(flash.read_bytes()).hexdigest())))

def prepare(out,case='boot'):
    out.mkdir(parents=True,exist_ok=False)
    nv=out/'nvram/asneo';nv.mkdir(parents=True);rom=out/'roms/asneo';rom.mkdir(parents=True)
    for name in ['smallos3kneorom.os3kos','os3kneorom.os3kos']:shutil.copyfile(FW/name,rom/name)
    from image import stock
    f=bytearray((OUT/'flash.bin').read_bytes());assert len(f)==0x200000
    assert f[:0x20000]==stock()[:0x20000]
    if case=='bad-kernel':f[0x21000]^=1
    if case=='bad-config':f[0x7ff04]^=1
    if case=='missing-primary':f[0x4ff80:0x50000]=b'\xff'*128
    if case=='missing-both':
        f[0x4ff80:0x50000]=b'\xff'*128;f[0x1fff80:]=b'\xff'*128
    if case=='false-validator':
        for off in [0x6ffa2,0x1fffa2]:f[off:off+6]=bytes.fromhex('70004e754e71')
    if case=='force-recovery':
        for off in [0x6ffa2,0x1fffa2]:f[off:off+6]=bytes.fromhex('60fe4e714e71')
    # The current emulator aperture is 4 MiB. The port owns only the first 2 MiB.
    (nv/'flashnv').write_bytes(f+b'\xff'*0x200000)
    return [str(WS/'mame/neodiag'),'asneo','-rompath',str(out/'roms'),'-nvram_directory',str(out/'nvram'),
            '-cfg_directory',str(out/'cfg'),'-window','-nomaximize','-sound','none','-skip_gameinfo']

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--font',choices=MODES,default='medium')
    p.add_argument('--prepare-only',type=Path,metavar='NEW_DIRECTORY');p.add_argument('--build-only',action='store_true');a=p.parse_args();build_image(a.font)
    if a.build_only:return
    if a.prepare_only:print(shlex.join(prepare(a.prepare_only.resolve())));return
    with tempfile.TemporaryDirectory(prefix='fuzix-neo-interactive-')as tmp:
        out=Path(tmp)/'session';command=prepare(out)
        print('Starting Neo FUZIX; close MAME to end this disposable session.',flush=True)
        subprocess.run(command,cwd=out,check=True)
if __name__=='__main__':main()
