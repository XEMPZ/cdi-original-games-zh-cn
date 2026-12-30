local m=manager.machine
local s=m.screens[":screen"]
local b=m.ioport.ports[":MOUSEBTN"].fields["Button 1"]
local f=io.open("trace.csv","w")
local mark={}
for token in (os.getenv("CLICK_TIMES") or "15.5"):gmatch("[^,]+") do table.insert(mark,assert(tonumber(token))) end
_G.cap=emu.register_frame_done(function()
 local t=m.time:as_double()
 local down=false
 for _,k in ipairs(mark) do if t>=k and t<k+.24 then down=true end end
 if down then b:set_value(1) else b:clear_value() end
 if s:frame_number()%50==0 then f:write(string.format("%d,%.6f\n",s:frame_number(),t));f:flush();s:snapshot(string.format("f%06d.png",s:frame_number())) end
end)

