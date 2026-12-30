local m=manager.machine
local s=m.screens[":screen"]
local cpu=m.devices[":maincpu"];local sp=cpu.spaces["program"]
local b1=m.ioport.ports[":MOUSEBTN"].fields["Button 1"]
local b2=m.ioport.ports[":MOUSEBTN"].fields["Button 2"]
local my=m.ioport.ports[":MOUSEY"].fields["Mouse Y"]
local mx=m.ioport.ports[":MOUSEX"].fields["Mouse X"]
local posx,posy=0,0
local state="boot";local click=0;local ready=false;local base=nil;local nextmove=0;local start=0
local function press() b1:set_value(1);click=12 end
local function now()return m.time:as_double() end
local function log(msg)print(string.format("%d %.3f %s",s:frame_number(),now(),msg))end
_G.cb=emu.register_frame_done(function()
 local t=now();local n=s:frame_number()
 if click>0 then click=click-1;if click==0 then b1:clear_value() end end
 if n%50==0 then s:snapshot(string.format("f%06d.png",n))end
 if state=="boot" then
  if t>=15.5 and not ready then ready=true;press()end
  if t>=51 then base=0xd03788;state="focus";nextmove=n end
 elseif state=="focus" then
  if n<nextmove then return end
  local mid,sel=sp:read_u8(base-6208),sp:read_u8(base-6210)
  log("menu "..mid..":"..sel)
  if mid==0 and sel==5 then press();state="help";start=t
  elseif mid==0 then posy=posy+(sel<5 and 14 or -14);my:set_value(posy&65535);nextmove=n+16
  elseif t>70 then log("menu timeout");m:exit()end
 elseif state=="help" and n%50==0 then log("help status "..sp:read_u8(base-6208)..":"..sp:read_u8(base-6210)) end
end)
