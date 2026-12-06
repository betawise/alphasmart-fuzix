-- Independent native-key editor acceptance; DDRAM and cursor AC are the oracle.
local machine=manager.machine;local m=machine.devices[':maincpu'].spaces.program
local frame,stage,offset,phase,baseline,stable,last=0,1,1,'prompt',0,0,nil
local held=nil
local first='AlphaSmart FUZIX editor'
local second='Type to edit this text.'
local third='Arrow keys move the cursor.'
local errorline='Cannot save: read-only flash. Press key.'
local stages={
 {input='ue /etc/demo\r',rows={first,second,third},r=0,c=0},
 {input='X',rows={'X'..first,second,third},r=0,c=1},
 {input={'RIGHT'},rows={'X'..first,second,third},r=0,c=2},
 {input='\b',rows={'XlphaSmart FUZIX editor',second,third},r=0,c=1},
 {input={'ESC'},rows={'XlphaSmart FUZIX editor',second,third},r=0,c=0},
 {input={'DOWN'},rows={'XlphaSmart FUZIX editor',second,third},r=1,c=0},
 {input={'UP'},rows={'XlphaSmart FUZIX editor',second,third},r=0,c=0},
 {input='\023',rows={'XlphaSmart FUZIX editor',second,third,errorline},r=3,c=math.min(#errorline,39)},
 {input=' ',rows={'XlphaSmart FUZIX editor',second,third},r=0,c=0},
 {input={'DOWN','DOWN','DOWN'},rows={second,third,'Ctrl-Q quits; Ctrl-W tries saving.'},r=2,c=0},
 {input={'UP','UP','UP'},rows={'XlphaSmart FUZIX editor',second,third},r=0,c=0},
 {input='\017',quit=true},
}
local special={RIGHT={col=6,mask=128},DOWN={col=5,mask=2},UP={col=7,mask=128},ESC={col=4,mask=128}}
local function field(col,mask)
 for _,f in pairs(machine.ioport.ports[':COL.'..col].fields)do if f.mask==mask then return f end end
 error('missing physical key')
end
local function release()
 if held then field(held.col,held.mask):clear_value();if held.shift then field(14,1):clear_value()end;if held.ctrl then field(12,128):clear_value()end end
end
local function screen()
 local rows={}
 for _,tag in ipairs({':ks0066_0',':ks0066_1'})do
  local d=emu.item(assert(machine.devices[tag].items['0/m_ddram']))
  for _,off in ipairs({0,64})do rows[#rows+1]=d:read_block(off,40)end
 end
 return table.concat(rows,'\n')
end
local function exact(lines)
 local rows={};for i=1,4 do local s=lines[i]or '';assert(#s<=40);rows[i]=s..string.rep(' ',40-#s)end
 return table.concat(rows,'\n')
end
local function text()
 local n=m:read_u32(0x3e000);assert(n<0x1ef0,'diagnostic capacity');local t={}
 for i=0,n-1 do t[#t+1]=string.char(m:read_u8(0x3e100+i))end
 return table.concat(t)
end
local function cursor(r,c)
 for i=0,1 do
  local d=machine.devices[':ks0066_'..i]
  local on=emu.item(assert(d.items['0/m_cursor_on'])):read(0)
  if i==math.floor(r/2)then
   if on==0 or emu.item(assert(d.items['0/m_ac'])):read(0)~=(r%2)*64+c then return false end
  elseif on~=0 then return false end
 end
 return true
end
local function done(ok,reason)
 release();print(reason);print('DDRAM '..screen():gsub('\n','|'))
 print(ok and 'EDITOR_PASS' or 'EDITOR_FAIL');print('PROBE_COMPLETE');machine:exit()
end
local function currentkey()
 local input=stages[stage].input
 local c
 if type(input)=='table'then c=input[offset]else c=input:sub(offset,offset)end
 if not c or c==''then return nil end
 return assert(special[c]or keymap[c],'unmapped test key')
end
emu.register_frame_done(function()
 frame=frame+1
 local ok,err=pcall(function()
  assert(frame<1200,'editor deadline stage '..stage..' phase '..phase)
  local s=screen();if s==last then stable=stable+1 else stable=0;last=s end
  if phase=='prompt'then if text():sub(-8)=='AS3000# 'then phase='press'end
  elseif phase=='press'then
   held=currentkey()
   if not held then phase='expect';stable=0;return end
   if held.shift then field(14,1):set_value(1)end
   if held.ctrl then field(12,128):set_value(1)end
   baseline=m:read_u32(0x3e008);field(held.col,held.mask):set_value(1);phase='down'
  elseif phase=='down'then
   if m:read_u32(0x3e008)>baseline then release();phase='up'end
  elseif phase=='up'then
   if(m:read_u8(0x3e010+held.col)&held.mask)==0 and m:read_u8(0x3e01e)==0 and(m:read_u8(0x3e01c)&128)==0 then offset=offset+1;phase='press'end
  elseif phase=='expect'then
   local t=stages[stage]
   if t.quit then
    if text():sub(-8)=='AS3000# 'then
     for i=0,1 do assert(emu.item(assert(machine.devices[':ks0066_'..i].items['0/m_cursor_on'])):read(0)==0,'cursor restored')end
     done(true,'PASS editor launch, insert, arrow movement, backspace, bounded Escape, save refusal, quit and terminal restoration')
    end
   elseif s==exact(t.rows)and stable>=3 and cursor(t.r,t.c)then
    assert(m:read_u8(0x3e00c)==0,'LCD busy timeout')
    print('PASS editor stage '..stage);stage=stage+1;offset=1;phase='press'
   end
  end
 end)
 if not ok then done(false,tostring(err))end
end)
