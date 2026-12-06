#!/usr/bin/env python3
"""Rebuild and accept the port with disposable media; retain no raw evidence."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'src'))
import argparse, subprocess, sys, tempfile
from pathlib import Path
from build import BASE, UP

def command(*args):
    r=subprocess.run([str(a) for a in args],capture_output=True,text=True)
    if r.returncode:
        print((r.stdout+r.stderr)[-12000:],file=sys.stderr)
        raise RuntimeError('failed: '+' '.join(map(str,args)))
    return r.stdout

def main():
    p=argparse.ArgumentParser();p.add_argument('--usb',action='store_true');a=p.parse_args()
    from prepare import prepare
    prepare('as3000')
    command(sys.executable,BASE/'src/inspect.py')
    command('make','-C',UP/'Standalone','-j2')
    command(sys.executable,BASE/'src/capacity.py')
    command(sys.executable,BASE/'src/build.py')
    with tempfile.TemporaryDirectory(prefix='os-fuzix-check-')as tmp:
        root=Path(tmp)
        command(sys.executable,BASE/'src/image.py')
        for case in ['boot','missing-trailer','wrong-identity','old-version','bad-kernel','false-validator','force-recovery']:
            text=command(sys.executable,BASE/'tests/as3000/run.py',root/case,'--case',case)
            assert 'ACCEPT_PASS' in text or 'RECOVERY_PASS' in text
            print('PASS',case,flush=True)
        command(sys.executable,BASE/'src/userspace.py')
        command(sys.executable,BASE/'src/image.py','--shell')
        text=command(sys.executable,BASE/'tests/as3000/run.py',root/'shell','--case','shell')
        assert 'SHELL_PASS' in text
        print('PASS upstream shell, external exec/fork/wait, file read, directory list, read-only refusal',flush=True)
        text=command(sys.executable,BASE/'tests/as3000/run.py',root/'editor','--case','editor')
        assert 'EDITOR_PASS' in text
        print('PASS editor native keys, scrolling, exact LCD text/cursor, read-only save refusal and shell return',flush=True)
        if a.usb:
            command(sys.executable,BASE/'tests/as3000/usb_recovery.py')
            print('PASS SmallROM USB recovery handshake',flush=True)
    print('PASS all requested checks; private run media and raw evidence removed')

if __name__=='__main__':main()
