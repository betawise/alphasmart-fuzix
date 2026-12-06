#!/usr/bin/env python3
"""Publish real MAME screenshots after exact, local LCD/cursor verification.

Uses disposable media and the existing native-key acceptance harness. The
screenshots are documentation assets, never the regression oracle. Raw media,
controller captures and logs are deleted when this command completes.
"""
import importlib.util,inspect,json,os,subprocess,sys,tempfile
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tests/neo'))
spec=importlib.util.spec_from_file_location('neo_acceptance',ROOT/'tests/neo/check.py')
check=importlib.util.module_from_spec(spec);spec.loader.exec_module(check)


def main():
    check.build_image('tiny')
    plan=check.plans(2,False)
    def add(name,lines,col,input):
        plan.append(dict(name=name,mode=2,lines=lines,row=0,col=col,cursor=1,
                         input=list(input),tail=None,pixels=check.bitmap(2,lines),
                         visible=check.bitmap(2,lines,(0,col))))
    add('tiny editor',check.DEMO[:9],0,'ue /etc/demo\r')
    prefix='EXPERIMENTAL: '
    add('native-key editing',[prefix+check.DEMO[0]]+check.DEMO[1:9],len(prefix),prefix)
    with tempfile.TemporaryDirectory(prefix='alphasmart-fuzix-doc-')as tmp:
        out=Path(tmp)/'session';command=check.prepare(out)
        before=(out/'nvram/asneo/flashnv').read_bytes()
        keys=check.keymap();keys[':']=dict(col=3,mask=4,shift=True)
        script='local symbols='+check.lua(json.loads((check.OUT/'symbols.json').read_text()))+'\nlocal keys='+check.lua(keys)+'\nlocal plan='+check.lua(plan)+'\nlocal deadline=2400\nlocal lcd_reader='+check.lua(str(ROOT/'tests/neo/support/NeoLCD.lua'))+'\n'
        source=(ROOT/'tests/neo/check.lua').read_text()
        # Capture only after the existing hide/sample/restore and cursor checks.
        # Verify the rendered screen against controller pixels before snapshotting.
        needle='    restore();m:write_u32(0x7c000,0);'
        assert source.count(needle)==1
        hook='''    local screen=machine.screens[':screen']
    for y=0,64 do for x=0,263 do
     assert(lcd.black(x,y)==((screen:pixel(x,y)&0xffffff)==0x25302a),'LCD/render parity')
    end end
    assert(screen:snapshot('frame-'..stage..'.png')==nil,'snapshot save failed')
'''
        parity="""local function render_matches()
 local screen=machine.screens[':screen']
 for y=0,64 do for x=0,263 do
  if lcd.black(x,y)~=((screen:pixel(x,y)&0xffffff)==0x25302a)then return false end
 end end
 return true
end
"""
        source=source.replace('emu.register_frame_done(function()',parity+'emu.register_frame_done(function()',1)
        restore_branch="elseif phase=='restore'then"
        pos=source.index(restore_branch)
        source=source[:pos]+source[pos:].replace('if returned()then','if returned() and render_matches()then',1)
        (out/'capture.lua').write_text(script+source.replace(needle,hook+needle))
        command+=['-video','none','-nothrottle','-snapshot_directory',str(out),
                  '-snapview','native','-snapsize','264x65','-autoboot_delay','0',
                  '-autoboot_script',str(out/'capture.lua'),'-seconds_to_run','45']
        result=subprocess.run(command,cwd=out,env={**os.environ,'SDL_VIDEODRIVER':'dummy'},
                              capture_output=True,text=True,timeout=100,check=True)
        assert 'NEO_PASS' in result.stdout and 'NEO_FAIL' not in result.stdout,result.stdout+result.stderr
        assert (out/'nvram/asneo/flashnv').read_bytes()==before,'guest changed flash'
        frames=[]
        for i,item in enumerate(plan,1):
            # Three equal cursor-free RAM samples, independently rasterized text.
            expected=[(v>>(7-bit))&1 for v in item['pixels'] for bit in range(8)]
            assert check.lcd_frames(out/f'stage-{i}.lcd.json')[0]==expected,item['name']
            # Also require every actual screenshot pixel, including COMS, to match.
            image=Image.open(out/f'frame-{i}.png').convert('RGB')
            assert image.size==(264,65),image.size
            expected=[(v>>(7-bit))&1 for v in item['visible'] for bit in range(8)]+[0]*264
            colors={(37,48,42):1,(192,201,170):0}
            assert [colors[p] for p in image.getdata()]==expected,item['name']
            frames.append(image.resize((1056,260),Image.Resampling.NEAREST))
        dest=ROOT/'docs/images';dest.mkdir(exist_ok=True)
        frames[-1].save(dest/'neo-tiny.png',optimize=True)
        frames[0].save(dest/'neo-tiny.gif',save_all=True,append_images=frames[1:],
                       duration=[1800,1400,2500],loop=0,disposal=2,optimize=False)
        assert Image.open(dest/'neo-tiny.png').convert('RGB').tobytes()==frames[-1].tobytes()
        with Image.open(dest/'neo-tiny.gif')as animation:
            assert animation.n_frames==len(frames)
            for i,frame in enumerate(frames):
                animation.seek(i)
                assert animation.convert('RGB').tobytes()==frame.tobytes(),'GIF frame changed pixels'
        print('PASS tiny boot/editor/native edits: exact LCD, cursor, render and screenshot pixels; flash unchanged')
        print('Published neo-tiny.png and neo-tiny.gif at exact 4x nearest-neighbour scale')

if __name__=='__main__':main()
