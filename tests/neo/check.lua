-- Exact offline pixel expectations are authored by check.py from source fonts.
local machine=manager.machine;local cpu=machine.devices[':maincpu'];local m=cpu.spaces.program
local lcd=dofile(lcd_reader)
local frame,stage,phase,offset,baseline,stable=0,1,'ready',1,0,0
local stage_start=0
local held,last,saved_cpu,saved_ram,old_cursor,captures=nil,nil,nil,nil,nil,{}
local names={'D0','D1','D2','D3','D4','D5','D6','D7','A0','A1','A2','A3','A4','A5','A6','USP','SP','PC','SR'}
local scratch,stack,code=0x7f000,0x7fe00,0x7ff00
local function field(row,mask)
 for _,f in pairs(machine.ioport.ports[':ROW'..row].fields)do if f.mask==mask then return f end end
 error('missing native key')
end
local function release()
 if held then field(held.col,held.mask):clear_value();if held.shift then field(14,1):clear_value()end;if held.ctrl then field(12,128):clear_value()end end
end
local function console()
 local n=m:read_u32(0x7c000);assert(n<0x2ef0,'transcript capacity')
 local t={};for i=0,n-1 do t[#t+1]=string.char(m:read_u8(0x7c100+i))end;return table.concat(t)
end
local function pixels(expected)
 local k=1
 for y=0,63 do for x=0,263 do
  local byte=expected:byte((k-1)//8+1);local bit=(byte>>(7-(k-1)%8))&1
  if lcd.black(x,y)~=(bit==1)then return false end;k=k+1
 end end
 return true
end
local function geometry(t)
 return m:read_u8(symbols.console_mode)==t.mode and m:read_u8(symbols.console_row)==t.row and m:read_u8(symbols.console_col)==t.col and m:read_u8(symbols.console_cursor)==t.cursor
end
local function cursor_call(mode)
 m:write_u16(code,0x60fe);m:write_u32(stack,code);m:write_u32(stack+4,mode)
 cpu.state.SR.value=0x2700;cpu.state.SP.value=stack;cpu.state.PC.value=symbols.lcd_cursor
end
local function park()
 assert(cpu.state.CURPC.value==symbols.plt_idle+4,'capture requires the instruction after idle STOP')
 saved_cpu={};saved_ram={}
 for _,n in ipairs(names)do saved_cpu[n]=cpu.state[n].value end
 saved_cpu.PC=cpu.state.CURPC.value -- PC is prefetched; resume the RTS after idle STOP.
 for i=0,4095 do saved_ram[i]=m:read_u8(scratch+i)end
 old_cursor=m:read_u8(symbols.console_cursor);cursor_call(0);phase='hide';baseline=frame
end
local function returned()
 return cpu.state.PC.value==code or cpu.state.PC.value==code+2
end
local function restore()
 for i=0,4095 do m:write_u8(scratch+i,saved_ram[i])end
 -- SR precedes SP because changing supervisor mode may exchange stack banks.
 cpu.state.SR.value=saved_cpu.SR
 for _,n in ipairs(names)do if n~='SR' and n~='PC'then cpu.state[n].value=saved_cpu[n]end end
 cpu.state.PC.value=saved_cpu.PC
end
local function finish(ok,reason)
 release();print(reason)
 if not ok then print(string.format('STATE PC=%x stage=%d phase=%s mode=%d row=%d col=%d cursor=%d',cpu.state.PC.value,stage,phase,m:read_u8(symbols.console_mode),m:read_u8(symbols.console_row),m:read_u8(symbols.console_col),m:read_u8(symbols.console_cursor)));print('CONSOLE '..console())end
 print(ok and 'NEO_PASS' or 'NEO_FAIL');machine:exit()
end
emu.register_frame_done(function()
 frame=frame+1
 local ok,err=pcall(function()
  assert(frame<deadline and frame-stage_start<900,'bounded Neo stage deadline')
  local raw=lcd.refresh();if raw==last then stable=stable+1 else last=raw;stable=0 end
  if phase=='hide'then
   assert(frame-baseline<30,'cursor API hide return deadline')
   if returned()then
    assert((cpu.state.D0.value&255)==old_cursor,'cursor API previous mode')
    assert(m:read_u8(symbols.console_cursor)==0,'cursor API hide')
    captures={};stable=0;phase='sample'
   end
   return
  elseif phase=='sample'then
   local t=plan[stage];assert(pixels(t.pixels),'cursor-free exact bitmap')
   captures[#captures+1]=lcd.frame()
   if #captures==3 then
    lcd.save('stage-'..stage..'.lcd.json',captures)
    cursor_call(old_cursor);phase='restore';baseline=frame
   end
   return
  elseif phase=='restore'then
   assert(frame-baseline<30,'cursor API restore return deadline')
   if returned()then
    assert((cpu.state.D0.value&255)==0,'cursor restore previous mode')
    assert(geometry(plan[stage]) and pixels(plan[stage].visible),'restored cursor geometry/pixels')
    restore();m:write_u32(0x7c000,0);print('PASS '..plan[stage].name);stage=stage+1;offset=1;stage_start=frame
    if stage>#plan then finish(true,'PASS exact controller pixels, cursor API, native input and TTY geometry');return end
    phase='press'
   end
   return
  end
  if phase=='ready'then
   if console():sub(-5)=='NEO# 'then phase='expect'end
  elseif phase=='press'then
   local input=plan[stage].input or {};local c=input[offset]
   if not c then phase='expect';stable=0;return end
   held=assert(keys[c],'missing physical input '..c)
   if held.shift then field(14,1):set_value(1)end
   if held.ctrl then field(12,128):set_value(1)end
   baseline=m:read_u32(0x7c008);field(held.col,held.mask):set_value(1);phase='down'
  elseif phase=='down'then
   if m:read_u32(0x7c008)>baseline then release();phase='up'end
  elseif phase=='up'then
   if(m:read_u8(0x7c010+held.col)&held.mask)==0 and m:read_u8(0x7c01e)==0 and(m:read_u8(0x7c01c)&128)==0 then offset=offset+1;phase='press'end
  elseif phase=='expect'then
   local t=plan[stage]
   if geometry(t) and pixels(t.visible) and stable>=3 and cpu.state.CURPC.value==symbols.plt_idle+4 then
    if t.tail then assert(console():sub(-#t.tail)==t.tail,'executed command output')end
    assert(m:read_u32(0x1f00)==0x56414c44 and m:read_u32(0x1f04)==1,'SmallROM validation')
    assert(m:read_u32(0xb0)==symbols.e_trap12 and m:read_u32(0x118)==symbols.interrupt,'syscall/timer vectors')
    park()
   end
  end
 end)
 if not ok then finish(false,tostring(err))end
end)
