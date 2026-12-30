-- Bounded natural gameplay probe: walk Zelda straight south from Vision Henge (6,22)
-- using ONLY real mouse movement (MOUSEX/MOUSEY), ZERO RAM writes!
-- Also tests whether walking east/south hits Forest of Ogbam or terrain obstacles.

local machine = manager.machine
local screen = machine.screens[":screen"]
local cpu = machine.devices[":maincpu"]
local sp = cpu and cpu.spaces["program"]

local run_dir = os.getenv("MAME_RUN_DIR") or "."
local log_f = io.open(run_dir .. "/lua_journal.txt", "w")
local target_name = (os.getenv("ZA_NAME") or "TEMPY"):upper()

local function now_sec() return machine.time:as_double() end
local function cur_frame() return screen and screen:frame_number() or -1 end
local function log(msg)
    local line = string.format("[t=%7.3fs f=%5d] %s", now_sec(), cur_frame(), msg)
    if log_f then log_f:write(line .. "\n"); log_f:flush() end
    print(line)
end

local btn1 = machine.ioport.ports[":MOUSEBTN"].fields["Button 1"]
local btn2 = machine.ioport.ports[":MOUSEBTN"].fields["Button 2"]
local mx_field = machine.ioport.ports[":MOUSEX"].fields["Mouse X"]
local my_field = machine.ioport.ports[":MOUSEY"].fields["Mouse Y"]

local b1_state,b2_state=0,0
local inlog=io.open("inputs.csv","w");inlog:write("frame,time,mx,my,b1,b2\n")
local mx_val, my_val = 32768, 32768
local est_x, est_y = 183, 268
mx_field:set_value(mx_val)
my_field:set_value(my_val)

local REC8 = { PLAY = {184, 304}, CREATE = {184, 378} }
local REC9 = { Done = {623, 131} }
for i = 0, 25 do
    local ch = string.char(65 + i)
    REC9[ch] = {162 + (i % 9) * 56, 282 + (i // 9) * 50}
end

local queue = {}
local function push_wait(frames) queue[#queue+1] = {kind="wait", frames=frames} end
local function push_snap(label) queue[#queue+1] = {kind="snap", label=label} end
local function push_move_to(tx, ty, label) queue[#queue+1] = {kind="move", tx=tx, ty=ty, label=label} end
local function push_click(which, hold, label) queue[#queue+1] = {kind="click", which=which or 1, hold=hold or 8, label=label} end
local function push_set_est(x, y, label) queue[#queue+1] = {kind="set_est", x=x, y=y, label=label} end
local function push_fn(fn, label) queue[#queue+1] = {kind="fn", fn=fn, label=label} end
local function push_rel_walk(dx, dy, frames, label)
    queue[#queue+1] = {kind="rel_walk", dx=dx, dy=dy, frames=frames, label=label}
end

local function click_pos(pos, label, post_wait)
    push_move_to(pos[1], pos[2], "move_" .. label)
    push_wait(10)
    push_click(1, 8, "click_" .. label)
    push_wait(post_wait or 25)
end

local function dump_state(tag)
    local a6 = 0xD08000
    local gptr = sp:read_u32(a6 - 0x7fd8)
    local sptr = (gptr >= 0x1000) and sp:read_u32(gptr + 0x1afc) or 0
    if sptr >= 0x1000 then
        local tid = sp:read_u16(sptr + 0x13c)
        local rid = sp:read_u16(sptr + 0x140)
        local owx = sp:read_u16(gptr + 0x12ec)
        local owy = sp:read_u16(gptr + 0x12ee)
        log(string.format("STATE[%s] tid=%d rid=%d ow=(%d,%d)", tag, tid, rid, owx, owy))
    end
end

-- Boot -> Create TEMPY -> PLAY -> skip intro
click_pos(REC8.CREATE, "CREATE", 180)
push_set_est(161, 246, "rec9_init")
for i = 1, #target_name do
    click_pos(REC9[target_name:sub(i,i)], "key_" .. target_name:sub(i,i), 22)
end
click_pos(REC9.Done, "Done", 830)
push_set_est(183, 268, "rec8_after_done")
click_pos(REC8.PLAY, "PLAY", 450)
push_click(1, 10, "skip_intro_1")
push_wait(280)
push_fn(function() dump_state("s0_start") end, "s0")

local booted = false
local active_boot = {}
local q_idx, q_active, q_wait = 1, false, 0
local mv_rem_x, mv_rem_y, mv_step = 0, 0, 12
local click_rem, click_which = 0, 0
local rw_dx, rw_dy, rw_rem = 0, 0, 0

local function boot_click(id, t0, dur)
    local t = now_sec()
    if t >= t0 and t < t0 + dur then
        if not active_boot[id] then active_boot[id] = true; btn1:set_value(1);b1_state=1 end
    elseif t >= t0 + dur and active_boot[id] == true then
        active_boot[id] = "done"; btn1:clear_value();b1_state=0
    end
end

local function set_btn(which, v)
    local f = (which == 2) and btn2 or btn1
    if which==2 then b2_state=v else b1_state=v end
    if v == 1 then f:set_value(1) else f:clear_value() end
end

local function step_delta(rem, max_step)
    if rem > max_step then return max_step
    elseif rem < -max_step then return -max_step
    else return rem end
end


local function rstr(a, n)
 local t={}
 for i=0,n-1 do
  local c=sp:read_u8(a+i)
  if c>=32 and c<127 then t[#t+1]=string.char(c) else t[#t+1]='.' end
 end
 return table.concat(t)
end
local function roominfo()
 local g=sp:read_u32(0xd00028)
 local p=sp:read_u32(g+0x1afc)
 local h=sp:read_u32(g+0x139a)
 local cur=rstr(p+0x144,4):gsub('%.+','')
 local n=rstr(p+0x14a,6):gsub('%.','')
 local e=rstr(p+0x150,6):gsub('%.','')
 local s=rstr(p+0x156,6):gsub('%.','')
 local w=rstr(p+0x15c,6):gsub('%.','')
 local nz={}
 for off=0,0x11e,2 do
  local val=sp:read_u16(p+off)
  if val~=0 then nz[#nz+1]=("%x=%d"):format(off,val) end
 end
 return ("ROOM %s N=%s E=%s S=%s W=%s RU=%d COMP=%d MAP?=%d ITEMS[%s]"):format(cur,n,e,s,w,sp:read_u16(p+0x10c),sp:read_u16(p+0x4a),sp:read_u16(p+0x6c),table.concat(nz,","))
end
local function status()
 local g=sp:read_u32(0xd00028)
 local p=sp:read_u32(g+0x1afc)
 local h=sp:read_u32(g+0x139a)
 local function v(a) return sp:read_u16(a) end

 return ("T%d.%d W%d,%d X%d,%d HP%d wand%d L%d R%d"):format(sp:read_u16(p+0x13c),sp:read_u16(p+0x140),sp:read_u16(g+0x12ec),sp:read_u16(g+0x12ee),v(h+44),v(h+46),v(h+34),v(p+2),v(p+128),v(p+0x10c))
end
local f=io.open("trace","w")
local function info(s)
 f:write(("%d %.3f %s\n"):format(cur_frame(),now_sec(),s));f:flush()
end
local function dump(adr,len,label)
 local t=io.open(label..".dat","wb")
 for a=adr,adr+len-1,2 do t:write(string.pack(">I2",sp:read_u16(a))) end
 t:close()
end
local seq={}
for w in ('D120 N210 D23 R160 N660 U170 N150 R16 U69 N60 D340 L376 N50 D255 L360 N30 LD42 D335 N500 L43 :S26 N170 D286 N250 R180 N70 A12 N35 R160 N70 A12 N30 D180 N80 L160 N60 A12 N30 L170 N60 U180 N50 A12 N40 D180 N80 R220 N100'):gmatch("%S+") do seq[#seq+1]=w end
local vf=io.open("voice-natural.csv","w")
local ff=io.open("frame.csv","w")
local lastv=-1
local function word()
 while #seq==0 do
  info('READY '..status())
  local line="end"
  for a in line:gmatch("%S+") do table.insert(seq,a) end
 end
 return table.remove(seq,1)
end
local count,dx,dy,b,last=0,0,0,0,''
local untilkey,untilvalue
local function pump()
 local st=status()
 if st~=last then info(st);last=st end
 if untilkey then
   local keys={st:match("T(%d+)%.(%d+) W(%d+),(%d+) X(%d+),(%d+) HP(%d+)")}
   local key=tonumber(keys[({T=1,J=2,E=3,W=3,S=4,N=4,R=5,L=5,D=6,U=6,H=7})[untilkey]])
   if (("NWLU"):find(untilkey) and key<=untilvalue) or (not ("NWLU"):find(untilkey) and key>=untilvalue) then count=0;info("TARGET "..st)
   elseif count==0 then info("TIMEOUT "..st) end
 end
 if count<=0 then
  untilkey=nil
  if b&1~=0 then btn1:clear_value();b1_state=0 end
  if b&2~=0 then btn2:clear_value();b2_state=0 end
  b=0
  while count<=0 do
   local w=word()
   info('DO '..w..' '..st)
   local cmd=w:sub(1,1);local arg=w:sub(2)
   if w=='end' then inlog:flush();machine:exit();count=10000;return
   elseif cmd=='@' then screen:snapshot(arg..".png")
   elseif cmd=='?' then info(roominfo())
   elseif cmd=='=' then
    local g=sp:read_u32(0xd00028);local p=sp:read_u32(g+0x1afc);local h=sp:read_u32(g+0x139a)
    info(("PTR g=%x p=%x h=%x cur=%s N=%s E=%s S=%s W=%s"):format(g,p,h,rstr(p+0x144,4),rstr(p+0x14a,6),rstr(p+0x150,6),rstr(p+0x156,6),rstr(p+0x15c,6)))
    for off=0x138,0x1d8,16 do
     local hx={};for j=0,15 do hx[#hx+1]=("%02x"):format(sp:read_u8(p+off+j)) end
     info(("  p+%03x: %s |%s|"):format(off,table.concat(hx," "),rstr(p+off,16)))
    end
   elseif cmd=='#' then local a,l,name=arg:match('(%x+),(%x+),(%w+)');dump(tonumber(a,16),tonumber(l,16),name)
   elseif cmd=='!' then if not st:find(arg,1,true) then info("FAIL "..arg);screen:snapshot("fail.png");machine:exit();count=10000;return else info("PASS "..arg) end
   else
    local dir,n=w:match('(%a+)(%d+)')
    if cmd==':' then
      untilkey=dir:sub(1,1);untilvalue=tonumber(n)
      dir=(({S='D',N='U',E='R',W='L',J='R',T='U'})[untilkey] or untilkey)..dir:sub(2)
      n='450'
    end
    dx,dy=0,0
    if dir then
     count=tonumber(n)
     for a,v in pairs({R={6,0},L={-6,0},U={0,-6},D={0,6},A={0,0,1},B={0,0,2}}) do
      if dir:find(a) then dx=dx+v[1];dy=dy+v[2];b=b|(v[3] or 0) end
     end
    else dx,dy,count=w:match('(-?%d+),(-?%d+),(%d+)');dx=tonumber(dx);dy=tonumber(dy);count=tonumber(count) end
    if b&1~=0 then btn1:set_value(1);b1_state=1 end
    if b&2~=0 then btn2:set_value(1);b2_state=1 end
    origin=st
   end
  end
 end
 if dx~=0 or dy~=0 then
  mx_val=(mx_val+dx)&65535;my_val=(my_val+dy)&65535
  mx_field:set_value(mx_val);my_field:set_value(my_val)
  if count==1 and origin==st then info('NO_PROGRESS '..st) end
 end
 count=count-1
end

_G.za_nat = emu.register_frame_done(function()
    local t = now_sec()
    local n=cur_frame()
    inlog:write(string.format("%d,%.6f,%d,%d,%d,%d\n",n,t,mx_val,my_val,b1_state,b2_state));if n%250==0 then inlog:flush() end
    if n>=2500 then
      local g=sp:read_u32(0xd00028)
      local v=g>0x30000 and g<0x80000 and sp:read_u16(g+0x1b48) or 0
      local rec=g>0x30000 and g<0x80000 and sp:read_u32(g+0x1b52) or -1
      local a=sp:read_u16(0xd0eb50);local tick=sp:read_u16(0xd0eb52)
      ff:write(string.format("%d,%.6f,%08x,%08x\n",n,t,sp:read_u32(0x300000),sp:read_u32(0x300a00)))
      if n%120==0 then ff:flush();screen:snapshot(string.format("nature_%06d.png",n)) end
      if v~=0 or v~=lastv or a~=0 or n%60==0 then vf:write(string.format("%d,%d,%d,%d,%d\n",n,v,rec,a,tick));vf:flush();lastv=v end
    end
    if not booted then
        boot_click("play_cdi", 15.5, 0.4)
        boot_click("skip1", 35.0, 0.3)
        boot_click("skip2", 45.0, 0.3)
        if t >= 59 then booted = true; log("BOOT_DONE") end
        return
    end
    if q_idx > #queue then pump();return end
    local act = queue[q_idx]
    if not q_active then
        q_active = true
        if act.kind == "wait" then q_wait = act.frames
        elseif act.kind == "snap" then
            screen:snapshot(act.label .. ".png"); log("SNAP " .. act.label .. ".png")
            q_idx = q_idx + 1; q_active = false
        elseif act.kind == "fn" then
            act.fn(); q_idx = q_idx + 1; q_active = false
        elseif act.kind == "set_est" then
            est_x, est_y = act.x, act.y; q_idx = q_idx + 1; q_active = false
        elseif act.kind == "move" then
            mv_rem_x = act.tx - est_x; mv_rem_y = act.ty - est_y
        elseif act.kind == "click" then
            click_which = act.which; click_rem = act.hold; set_btn(click_which, 1)
        elseif act.kind == "rel_walk" then
            rw_dx, rw_dy, rw_rem = act.dx, act.dy, act.frames
        end
        return
    end
    if act.kind == "wait" then
        q_wait = q_wait - 1
        if q_wait <= 0 then q_idx = q_idx + 1; q_active = false end
    elseif act.kind == "rel_walk" then
        mx_val = mx_val + rw_dx; my_val = my_val + rw_dy
        mx_field:set_value(mx_val); my_field:set_value(my_val)
        rw_rem = rw_rem - 1
        if rw_rem <= 0 then q_idx = q_idx + 1; q_active = false end
    elseif act.kind == "move" then
        local dx = step_delta(mv_rem_x, mv_step); local dy = step_delta(mv_rem_y, mv_step)
        if dx ~= 0 or dy ~= 0 then
            mx_val = mx_val + dx; my_val = my_val + dy
            mx_field:set_value(mx_val); my_field:set_value(my_val)
            mv_rem_x = mv_rem_x - dx; mv_rem_y = mv_rem_y - dy
            est_x = est_x + dx; est_y = est_y + dy
        else q_idx = q_idx + 1; q_active = false end
    elseif act.kind == "click" then
        click_rem = click_rem - 1
        if click_rem <= 0 then
            set_btn(click_which, 0); q_idx = q_idx + 1; q_active = false
        end
    end
end)
log("ZA_NAT_WALK_PROBE START")
