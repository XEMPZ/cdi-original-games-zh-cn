local m=manager.machine
local s=m.screens[":screen"]
local b=m.ioport.ports[":MOUSEBTN"].fields["Button 1"]
local sp=m.devices[":maincpu"].spaces["program"]
local f=io.open("frame.csv","w")
local last=0
local lo,hi=tonumber(os.getenv("LO")),tonumber(os.getenv("HI"))
local skip=tonumber(os.getenv("SKIP"))
_G.cap=emu.register_frame_done(function()
 local t=m.time:as_double()
 local n=s:frame_number()
 if (t>=15.5 and t<15.9) or (t>=skip and t<skip+.18) then b:set_value(1) else b:clear_value() end
 if t>=18 then
  f:write(string.format("%d,%.6f",n,t))
  for i=0,4 do f:write(string.format(",%08x",sp:read_u32(0x300000+0xa00*i))) end
  f:write("\n")
  if n%60==0 then f:flush() end
  if t>=last or (t>=lo and t<hi and n%10==0) then
   s:snapshot(string.format("f%06d.png",n))
   if t>=last then last=t+1 end
  end
 end
end)

