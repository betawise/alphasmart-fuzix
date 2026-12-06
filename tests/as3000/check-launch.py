#!/usr/bin/env python3
"""Check interactive-launch media using exact DDRAM, without opening a GUI."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'src'))
import os, subprocess, tempfile
from pathlib import Path
from launch import build_image, prepare

build_image()
with tempfile.TemporaryDirectory(prefix='os-fuzix-launch-check-')as tmp:
    out=Path(tmp)/'session';command=prepare(out)
    script=out/'check.lua'
    script.write_text('''
local machine=manager.machine
local frames,stable=0,0
local function row(s)return s..string.rep(' ',40-#s)end
local expected=table.concat({row('Starting /init'),row('AS3000 ROFS ERRNO PASS'),row('AS3000 SHELL INIT'),row('AS3000# ')},'\\n')
emu.register_frame_done(function()
 frames=frames+1
 local rows={}
 for _,tag in ipairs({':ks0066_0',':ks0066_1'})do
  local d=emu.item(assert(machine.devices[tag].items['0/m_ddram']))
  for _,off in ipairs({0,64})do rows[#rows+1]=d:read_block(off,40)end
 end
 if table.concat(rows,'\\n')==expected then stable=stable+1 else stable=0 end
 if stable>=3 then print('LAUNCH_PASS');machine:exit()
 elseif frames>=240 then print('LAUNCH_FAIL '..table.concat(rows,'|'));machine:exit()end
end)
''')
    command.remove('-window');command.remove('-nomaximize')
    command+=['-video','none','-nothrottle','-autoboot_delay','0',
              '-autoboot_script',str(script),'-seconds_to_run','6']
    r=subprocess.run(command,cwd=out,env={**os.environ,'SDL_VIDEODRIVER':'dummy'},
                     capture_output=True,text=True,timeout=45,check=True)
    assert 'LAUNCH_PASS' in r.stdout+r.stderr,r.stdout+r.stderr
    print('PASS interactive launch media: exact stable LCD shell prompt; no injected input')
