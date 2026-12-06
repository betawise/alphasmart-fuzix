-- Native matrix input drives an upstream FUZIX shell. No injected TTY bytes.
local machine=manager.machine
local cpu=machine.devices[':maincpu'];local m=cpu.spaces.program
local frames,stage,offset,phase,baseline=0,1,1,'ready',0
local held=nil;local begin=0
local tests={
 {'/bin/echo EXTERNAL_OK\r','\r\nEXTERNAL_OK\r\n'},
 {'/bin/cat /etc/probe\r','\r\nAS3000 FLASH ROOT FILE OK\r\n'},
 {'/bin/ls /bin\r','sh'},
 {'echo fail > /test\r','\r\n/test: cannot create\r\n'},
}
local function field(col,mask)
 for _,f in pairs(machine.ioport.ports[':COL.'..col].fields)do if f.mask==mask then return f end end
 error('missing field')
end
local function text()
 local n=m:read_u32(0x3e000);assert(n<0x1ef0,'console capacity')
 local t={};for i=0,n-1 do t[#t+1]=string.char(m:read_u8(0x3e100+i))end
 return table.concat(t)
end
local function release()
 if held then field(held.col,held.mask):clear_value();if held.shift then field(14,1):clear_value()end;held=nil end
end
local function result(pass,reason)
 release();local t=text();local f=assert(io.open('console.txt','w'));f:write(t);f:close()
 print(reason);print(pass and 'SHELL_PASS' or 'SHELL_FAIL');print('PROBE_COMPLETE');machine:exit()
end
emu.register_frame_done(function()
 frames=frames+1
 local ok,err=pcall(function()
  local t=text()
  if frames%25==0 then local f=assert(io.open('console.txt','w'));f:write(t);f:close()end
  assert(not t:find('unexpected trap',1,true),'unexpected CPU trap')
  assert(frames<1200,'shell deadline')
  if phase=='ready' then
   if t:sub(-8)=='AS3000# 'then
    assert(t:find('AS3000 ROFS ERRNO PASS\r\n',1,true),'EROFS syscall result')
    print('PASS shell prompt '..stage)
    if stage>#tests then result(true,'PASS upstream shell, exec/fork/wait, flash read, read-only refusal');return end
    begin=#t;offset=1;phase='press'
   end
  elseif phase=='press' then
   local c=tests[stage][1]:sub(offset,offset)
   if c==''then phase='response';return end
   local k=assert(keymap[c],'unmapped input '..c);held=k
   if k.shift then field(14,1):set_value(1)end
   baseline=m:read_u32(0x3e008);field(k.col,k.mask):set_value(1);phase='down'
  elseif phase=='down' then
   if m:read_u32(0x3e008)>baseline then release();phase='up'end
  elseif phase=='up' then
   local k=keymap[tests[stage][1]:sub(offset,offset)]
   if (m:read_u8(0x3e010+k.col)&k.mask)==0 and m:read_u8(0x3e01e)==0 then offset=offset+1;phase='press'end
  elseif phase=='response' then
   if t:sub(-8)=='AS3000# 'then
    local response=t:sub(begin+1)
    assert(response:lower():find(tests[stage][2]:lower(),1,true),'unexpected command result '..response)
    print('PASS shell command '..stage);stage=stage+1;phase='ready'
   end
  end
 end)
 if not ok then result(false,tostring(err))end
end)
