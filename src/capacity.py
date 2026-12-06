#!/usr/bin/env python3
"""Check the bundled FTL's capacity at the actual proposed geometries."""
import subprocess, tempfile
from pathlib import Path
from build import UP

def main():
    with tempfile.TemporaryDirectory(prefix='os-fuzix-capacity-')as tmp:
        p=Path(tmp);(p/'empty').write_bytes(b'')
        for erase,kib in [(65536,832),(131072,640)]:
            r=subprocess.run([str(UP/'Standalone/mkftl'),'-p','512','-e',str(erase),
                '-s',str(kib),'-g','2',str(p/'empty'),'-o',str(p/'flash')],
                capture_output=True,text=True,check=True)
            assert 'Maximum logical size: 0kB (0 sectors)' in r.stdout,r.stdout
            print(f'PASS documented Dhara limit: {kib} KiB / {erase//1024} KiB erase blocks -> 0 sectors')

if __name__=='__main__':main()
