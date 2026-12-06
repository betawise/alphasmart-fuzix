-- SmallROM control-flow acceptance only. No unsupported-font screen decoding.
local machine=manager.machine;local cpu=machine.devices[':maincpu'];local m=cpu.spaces.program
local frame,updater,waiting,ack,password_enter,password_ok=0,0,0,0,0,false
local function key(code,on)
 for _,f in pairs(machine.ioport.ports[':ROW'..(code&15)].fields)do
  if f.mask==(1<<(code>>4))then if on then f:set_value(1)else f:clear_value()end;return end
 end
 error('unmapped raw recovery key')
end
local chord={0x6e,0x60,0x62,0x73};local password={0x3a,0x3d,0x7f,0x30,0x3a}
local phase,index,baseline='automatic',1,0
if manual then for _,code in ipairs(chord)do key(code,true)end;phase='chord'end
local function finish(ok,why)
 for _,code in ipairs(chord)do key(code,false)end
 for _,code in ipairs(password)do key(code,false)end
 print(why);print(ok and 'RECOVERY_PASS' or 'RECOVERY_FAIL');machine:exit()
end
emu.register_frame_done(function()
 frame=frame+1
 local ok,err=pcall(function()
  assert(frame<900,'recovery deadline '..phase)
  local pc=cpu.state.CURPC.value
  local scan=pc>=0x400772 and pc<=0x400796
  local sp=cpu.state.SP.value
  local ret=scan and m:read_u32(sp+8)or 0
  local caller_index=scan and m:read_u32(sp+4)or 0
  if phase=='chord'and ret==0x4013f8 then
   for _,code in ipairs(chord)do key(code,false)end
   phase='release'
  elseif phase=='release'and ret==0x4013fe and caller_index==index-1 then
   key(password[index],true);phase='pressed'
  elseif phase=='pressed'and ret==0x4013f8 and caller_index==index then
   key(password[index],false);index=index+1;phase='release'
  end
  if (pc>=0x401594 and pc<=0x40161e)or(pc>=0x401766 and pc<=0x401784)then updater=updater+1 end
  if manual and phase=='pressed'and index==5 and updater>3 then key(password[5],false);index=6;password_ok=true end
  if updater>3 and m:read_u16(0xfffff900)==0xe100 then
   assert(m:read_u32(0x1f10)==0,'rejected kernel entered')
   if manual then
    assert(password_ok and index==6,'native password failed')
    assert(m:read_u32(0x1f00)==0,'hung validator reached before manual recovery')
   elseif crc_rejected then
    assert(m:read_u32(0x1f00)==0x56414c44 and m:read_u32(0x1f04)==0,'CRC gate not rejected')
   else assert(m:read_u32(0x1f00)==0,'validator body unexpectedly entered')end
   finish(true,'PASS '..case_name..': real SmallROM updater polling loop, UART and no kernel entry')
  end
 end)
 if not ok then finish(false,tostring(err)..string.format(' PC=%x phase=%s wait=%d ack=%d updater=%d',cpu.state.PC.value,phase,waiting,ack,updater))end
end)
