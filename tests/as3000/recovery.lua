-- Native firmware, native key matrix. DDRAM/CPU predicates, no screenshots.
local machine=manager.machine
local cpu=machine.devices[':maincpu']
local m=cpu.spaces.program
local frames,stable,last,phase,index,idle,baseline=0,0,nil,'chord',1,0,0
local password={0x3a,0x3d,0x7f,0x30,0x3a}
local chord={0x6e,0x60,0x62,0x73}
local function key(code,down)
 local col=code&15;local mask=1<<(code>>4)
 for _,f in pairs(machine.ioport.ports[':COL.'..col].fields)do
  if f.mask==mask then if down then f:set_value(1)else f:clear_value()end;return end
 end
 error('missing key '..code)
end
local function screen()
 local rows={}
 for _,tag in ipairs({':ks0066_0',':ks0066_1'})do
  local d=emu.item(assert(machine.devices[tag].items['0/m_ddram']))
  for _,off in ipairs({0,64})do rows[#rows+1]=d:read_block(off,40)end
 end
 return table.concat(rows,'\n')
end
for _,code in ipairs(chord)do key(code,true)end
emu.register_frame_done(function()
 frames=frames+1
 if phase=='usb'then
  local f=io.open('quit','r');if f then f:close();print('PROBE_COMPLETE');machine:exit()end
  assert(frames<3600,'USB recovery deadline');return
 end
 local s=screen();local pc=cpu.state.PC.value
 if phase=='chord' and s:find('Enter Small ROM Password:',1,true)then
  for _,code in ipairs(chord)do key(code,false)end
  print('PASS native recovery chord reached password');phase='released';baseline=idle
 elseif phase=='released' and pc>=0x400620 and pc<0x400642 and m:read_u32(cpu.state.SP.value)==0x400b98 then
  key(password[index],true);phase='pressed'
 elseif phase=='pressed' then
  local _,stars=s:gsub('%*','')
  if stars>=index or (index==5 and pc>=0x400c00 and pc<0x403600)then
   key(password[index],false);print('PASS password key '..index)
   index=index+1;baseline=idle;phase=index==6 and 'recovery' or 'released'
  end
 end
 local function row(text)return text..string.rep(' ',40-#text)end
 local expected=row('Small ROM Updater:')..'\n'..
  row('Waiting for USB or AlphaHub connection.')..'\n'..
  string.rep(' ',40)..'\n'..string.rep(' ',40)
 if phase=='recovery' and pc>=0x400c00 and pc<0x403600 and s==expected and s==last then stable=stable+1 else stable=0 end
 last=s
 if stable>=3 or frames>=240 then
  print(string.format('RECOVERY phase=%s pc=%x uart=%x validator=%x kernel=%x',phase,pc,m:read_u16(0xfffff900),m:read_u32(0x1f00),m:read_u32(0x1f10)))
  print('DDRAM '..s:gsub('\n','|'))
  if stable>=3 and m:read_u32(0x1f00)==0 and m:read_u32(0x1f10)==0 and m:read_u16(0xfffff900)==0xe100 then print('RECOVERY_PASS')else print('RECOVERY_FAIL')end
  if usb_hold and stable>=3 then local f=assert(io.open('ready','w'));f:write('ready');f:close();phase='usb'else print('PROBE_COMPLETE');machine:exit()end
 end
end)
