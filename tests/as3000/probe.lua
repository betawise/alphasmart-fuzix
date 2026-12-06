-- Acceptance oracle: explicit controller DDRAM, CPU vectors and RAM predicates.
local machine=manager.machine
local cpu=machine.devices[':maincpu'];local m=cpu.spaces.program
local frame,sent,stable,last=0,0,0,nil
local phase='boot';local ticks0=nil
local function key(col,mask,down)
 for _,f in pairs(machine.ioport.ports[':COL.'..col].fields)do
  if f.mask==mask then if down then f:set_value(1)else f:clear_value()end;return end
 end
 error('missing native key')
end
local function console()
 local n=m:read_u32(0x3e000);assert(n<0x1ef0,'console capacity')
 local s={};for i=0,n-1 do s[#s+1]=string.char(m:read_u8(0x3e100+i))end
 return table.concat(s)
end
local function lcd()
 local rows={}
 for _,tag in ipairs({':ks0066_0',':ks0066_1'})do
  local dev=machine.devices[tag];local d=emu.item(assert(dev.items['0/m_ddram']))
  for _,off in ipairs({0,64})do rows[#rows+1]=d:read_block(off,40)end
 end
 return table.concat(rows,'\n')
end
local function exact(lines)
 local rows={};for i=1,4 do local s=lines[i]or '';assert(#s<=40);rows[i]=s..string.rep(' ',40-#s)end
 return table.concat(rows,'\n')
end
local function finish(ok,why)
 key(12,4,false);key(9,64,false)
 local f=assert(io.open('console.txt','w'));f:write(console());f:close()
 print(why);print('DDRAM '..lcd():gsub('\n','|'))
 print(string.format('MARKERS validate=%x result=%d kernel=%x entrySP=%x entrySR=%x keys=%d',m:read_u32(0x1f00),m:read_u32(0x1f04),m:read_u32(0x1f10),m:read_u32(0x1f14),m:read_u16(0x1f18),m:read_u32(0x3e008)))
 print(ok and 'ACCEPT_PASS' or 'ACCEPT_FAIL');print('PROBE_COMPLETE');machine:exit()
end
emu.register_frame_done(function()
 frame=frame+1
 local ok,err=pcall(function()
  assert(frame<600,'acceptance deadline')
  local screen=lcd()
  if screen==last then stable=stable+1 else stable=0;last=screen end
  if case_name~='boot' then
   local expected=exact({'Small ROM Updater:','Waiting for USB or AlphaHub connection.'})
   if screen==expected and stable>=3 then
    assert(m:read_u32(0x1f10)==0,'kernel entered after rejection')
    assert(m:read_u16(0xfffff900)==0xe100,'updater UART initialization')
    if case_name=='bad-kernel'then
     assert(m:read_u32(0x1f00)==0x56414c44 and m:read_u32(0x1f04)==0,'CRC rejection')
    else assert(m:read_u32(0x1f00)==0,'validator called before admission')end
    finish(true,'PASS automatic SmallROM fallback '..case_name)
   end
   return
  end
  local text=console()
  assert(not text:find('unexpected trap',1,true),'unexpected CPU trap')
  if text:find('USERMODE PID1 OK',1,true)then
   if sent==0 then key(12,4,true);sent=1;ticks0=m:read_u32(symbols.ticks)
   elseif sent==1 and m:read_u32(0x3e008)>=1 then key(12,4,false);sent=2
   elseif sent==2 and m:read_u8(0x3e01c)==0 then key(9,64,true);sent=3
   elseif sent==3 and m:read_u32(0x3e008)>=2 then key(9,64,false);sent=4 end
  end
  local expected=exact({'AS3000 FUZIX USERMODE PID1 OK','a','AS3000 NATIVE KEY READ PASS'})
  if sent==4 and text:find('AS3000 NATIVE KEY READ PASS\r\n',1,true)and screen==expected and stable>=3 then
   assert(m:read_u32(0x1f00)==0x56414c44 and m:read_u32(0x1f04)==1,'validator admission')
   assert(m:read_u32(0x1f10)==0x46555a58,'kernel handoff')
   assert(m:read_u32(0x1f14)==0x3ffe8,'SmallROM handoff stack')
   assert((m:read_u16(0x1f18)&0x2700)==0x2700,'SmallROM handoff supervisor/mask')
   assert(m:read_u32(0xb0)==symbols.e_trap12,'syscall vector')
   assert(m:read_u32(0x118)==symbols.interrupt,'timer vector')
   assert(m:read_u8(0x3e030)==97 and m:read_u8(0x3e031)==13,'native matrix bytes')
   assert(m:read_u8(0x3e00c)==0,'LCD busy deadline')
   assert(m:read_u32(symbols.ticks)~=ticks0,'timer advanced')
   for _,tag in ipairs({':ks0066_0',':ks0066_1'})do
    local d=machine.devices[tag]
    for _,name in ipairs({'m_cursor_on','m_blink_on'})do assert(emu.item(assert(d.items['0/'..name])):read(0)==0,'LCD cursor/blink')end
    assert(emu.item(assert(d.items['0/m_display_on'])):read(0)~=0,'LCD display enabled')
   end
   finish(true,'PASS kernel XIP, user PID1/syscalls, native keyboard, exact stable DDRAM, independent vectors/timer')
  end
 end)
 if not ok then finish(false,tostring(err))end
end)
