#!/usr/bin/env python3
"""Check Neo SmallROM rejection and native manual bypass on disposable media."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'neo'))
import inspect,os,subprocess,tempfile
from common import *
from launch import prepare,build_image

def execute(out,case):
    command=prepare(out,case);before=(out/'nvram/asneo/flashnv').read_bytes()
    script='local case_name="'+case+'"\nlocal manual='+str(case=='force-recovery').lower()+'\nlocal crc_rejected='+str(case in ['bad-kernel','bad-config']).lower()+'\n'
    (out/'recovery.lua').write_text(script+(BASE/'tests/neo/recovery.lua').read_text())
    command+=['-video','none','-nothrottle','-autoboot_delay','0','-autoboot_script',str(out/'recovery.lua'),'-seconds_to_run','18']
    with (out/'mame.log').open('w')as log:subprocess.run(command,cwd=out,env={**os.environ,'SDL_VIDEODRIVER':'dummy'},stdout=log,stderr=subprocess.STDOUT,timeout=60,check=True)
    log=(out/'mame.log').read_text();assert 'RECOVERY_PASS' in log and 'RECOVERY_FAIL' not in log and 'LUA ERROR' not in log,log
    assert (out/'nvram/asneo/flashnv').read_bytes()==before,'flash changed'
    print('PASS',case,'SmallROM control flow; flash unchanged',flush=True)

def main():
    with tempfile.TemporaryDirectory(prefix='fuzix-neo-recovery-')as tmp:
        for case in ['missing-both','false-validator','bad-kernel','bad-config','force-recovery']:execute(Path(tmp)/case,case)
if __name__=='__main__':main()
