-- X-ray tilemap + sprite scanner + optional pure-natural/debug-entry action runner
-- for Link: FOE and Zelda: WOG on MAME 0.289.
-- Strictly distinguishes PURE_NATURAL vs DEBUG_ENTRY+NATURAL_PLAY vs DEBUG_ASSIST.
--
-- Env vars:
--   LW_GAME      = "link" | "wand"
--   LW_TAG       = label
--   LW_ENTRY     = "natural" | "debug_hs"
--   LW_STAGE_IDX = hotspot index (0..15)
--   LW_SAVE_SLOT = optional savestate name to save on stage enter
--   LW_SCAN_ONLY = "1" to dump tilemap special tiles & exit cleanly
--   LW_ACTIONS   = optional DSL actions (same as lw_explorer.lua + GOTO_XY / TRYDOOR / FIGHT / SNAP)
--   LW_LOAD_ONLY = "1" if started with -state
--   LW_GOD       = "1" [DEBUG_ASSIST] keep dmg=0, dead=0
--   LW_RUBIES    = optional int [DEBUG_ASSIST] set rubies

local machine = manager.machine
local screen  = machine.screens[":screen"]
local cpu     = machine.devices[":maincpu"]
local sp      = cpu and cpu.spaces["program"]

local game       = os.getenv("LW_GAME")      or "link"
local tag        = os.getenv("LW_TAG")       or game
local entry_mode = os.getenv("LW_ENTRY")     or "natural"
local stage_idx  = tonumber(os.getenv("LW_STAGE_IDX") or "0")
local save_slot  = os.getenv("LW_SAVE_SLOT")
local scan_only  = (os.getenv("LW_SCAN_ONLY") == "1")
local load_only  = (os.getenv("LW_LOAD_ONLY") == "1")
local act_str    = os.getenv("LW_ACTIONS")   or ""
local god_mode   = (os.getenv("LW_GOD") == "1")
local set_rub    = tonumber(os.getenv("LW_RUBIES") or "")

local cfg = (game == "link") and {
    mod_name = "cdi_link", mod_name_hex = "6364695f6c696e6b",
    menu_id_disp = -6208, menu_sel_disp = -6210,
    game_state_disp = -11218, fb_base_disp = -8674,
    level_id_disp = -8782, map_ptr_disp = -8794, map_w_disp = -5424, map_h_disp = -5420,
    pos_x_disp = -7678, pos_y_disp = -7674,
    crouch_disp = -7659, btn_disp = -9090,
    damage_disp = -10140, dead_disp = -10164,
    rubies_disp = -11120, qty_arr_disp = -11162,
    got_flag_disp = -10176, got_item_disp = -4402,
    rubies_flag_disp = -10174, cs_id_disp = -10184,
    cursor_x = -5534, cursor_y = -5538, scroll_x = -11238, scroll_y = -11242,
    cur_hs = -5578, gate_all = -5582, enabled_flags = -11778,
    ht_base = -13688, ht_count = 16, label_slot_base = -5662,
    tools_disp = -3592,
} or {
    mod_name = "cdi_zelda", mod_name_hex = "6364695f7a656c6461",
    menu_id_disp = -6260, menu_sel_disp = -6262,
    game_state_disp = -11284, fb_base_disp = -8740,
    level_id_disp = -8848, map_ptr_disp = -8860, map_w_disp = -5422, map_h_disp = -5420,
    pos_x_disp = -7738, pos_y_disp = -7734,
    crouch_disp = -7719, btn_disp = -9156,
    damage_disp = -10206, dead_disp = -10230,
    rubies_disp = -11188, qty_arr_disp = -11228,
    got_flag_disp = -10242, got_item_disp = -4402,
    rubies_flag_disp = -10240, cs_id_disp = -10250,
    cursor_x = -5532, cursor_y = -5536, scroll_x = -11306, scroll_y = -11310,
    cur_hs = -5576, gate_all = -5580, enabled_flags = -11846,
    ht_base = -13850, ht_count = 15, label_slot_base = -5656,
    tools_disp = -3592,
}

local btn1 = machine.ioport.ports[":MOUSEBTN"].fields["Button 1"]
local btn2 = machine.ioport.ports[":MOUSEBTN"].fields["Button 2"]
local mx_field = machine.ioport.ports[":MOUSEX"] and machine.ioport.ports[":MOUSEX"].fields["Mouse X"]
local my_field = machine.ioport.ports[":MOUSEY"] and machine.ioport.ports[":MOUSEY"].fields["Mouse Y"]
local mx_acc, my_acc, click_hold = 0, 0, 0
local wake_done = {}

local function now_sec() return machine.time:as_double() end
local function log(msg)
    print(string.format("[scan:%s t=%7.3fs f=%5d] %s", tag, now_sec(), screen:frame_number(), msg))
end
local function dump_hex(addr, len)
    local t = {}
    for i = 0, len - 1 do t[#t+1] = string.format("%02x", sp:read_u8(addr + i)) end
    return table.concat(t)
end
local function rd_s32(a5, disp)
    local v = sp:read_u32(a5 + disp)
    return (v >= 0x80000000) and (v - 0x100000000) or v
end
local function press_b1(f) btn1:set_value(1); click_hold = f or 12 end
local function move_rel(dx, dy)
    if dx and dx ~= 0 and mx_field then mx_acc = mx_acc + dx; mx_field:set_value(mx_acc & 65535) end
    if dy and dy ~= 0 and my_field then my_acc = my_acc + dy; my_field:set_value(my_acc & 65535) end
end
local function release_btns()
    if btn1 then btn1:clear_value() end
    if btn2 then btn2:clear_value() end
end

local mod_base = nil
local function find_mod()
    if mod_base then return mod_base end
    for _, rng in ipairs({{0x200000, 0x27FFFC}, {0x000000, 0x07FFFC}}) do
        for a = rng[1], rng[2], 2 do
            if sp:read_u16(a) == 0x4afc and sp:read_u32(a + 4) >= 100000 and sp:read_u32(a + 4) <= 160000 then
                if dump_hex(a + sp:read_u32(a + 12), #cfg.mod_name) == cfg.mod_name_hex then
                    mod_base = a; return a
                end
            end
        end
    end
    return nil
end

local function read_hs(a5, i)
    local base = a5 + cfg.ht_base + 18 * i
    return {
        lx = sp:read_u16(base + 0), ly = sp:read_u16(base + 2),
        w  = sp:read_u16(base + 4), h  = sp:read_u16(base + 6),
        tx = sp:read_u16(base + 8), ty = sp:read_u16(base + 10),
        tw = sp:read_u16(base + 12), th = sp:read_u16(base + 14),
        slot = sp:read_u32(a5 + cfg.label_slot_base + 4 * i),
    }
end

local function read_enabled_str(a5)
    local t = {}
    for i = 0, cfg.ht_count - 1 do
        if sp:read_u8(a5 + cfg.enabled_flags + i) ~= 0 then t[#t+1] = tostring(i) end
    end
    return table.concat(t, ",")
end


local actions={}
for tok in act_str:gmatch("%S+") do
 local op,arg=tok:match("^(%a+)(.*)")
 actions[#actions+1]={op,arg,tonumber(arg)}
end
local saved_a5,hs_target,state,mf,move_cd,move_tries=nil,nil,"boot",0,0,0
local a,f,i,j=0,0,1,0
local function on_enter(base)
 saved_a5=base;a=base;state="run"
 log(string.format("BASE %x %s %s",a,game,act_str))
end
local function r(d) return rd_s32(a,d) end
local function b(d) return sp:read_u8(a+d) end
local function u(d) return sp:read_u16(a+d) end
local function qty()
 local t={}
 for k=0,(game=='link' and 19 or 18) do local n=u(cfg.qty_arr_disp+k*2);if n~=0 then t[#t+1]=k..":"..n end end
 if game=="wand" then t[#t+1]="oil:"..u(cfg.rubies_disp+2) end
 return table.concat(t,",")
end
local function grid()
 local p,w,h=r(cfg.map_ptr_disp),r(cfg.map_w_disp),r(cfg.map_w_disp-8)
 log("GRID "..p.." "..w.." "..h)
 if w>1000 or w<8 then return end
 local raw=io.open("map"..r(cfg.level_id_disp)..".bin","wb")
 for y=0,math.min(math.floor(17280/w)-1,199,h>0 and h-1 or 179) do local row={};for x=0,w-1 do row[#row+1]=string.char(b(p-a+y*w+x)) end;raw:write(table.concat(row)) end;raw:close()
 local out=io.open("room"..r(cfg.level_id_disp)..".txt","w")
 for y=0,math.min(math.floor(17280/w)-1,199,h>0 and h-1 or 179) do
  local line={}
  for x=0,w-1 do local v=b(p-a+y*w+x);line[#line+1]=(v==0 and " " or v<32 and string.format("%x",v%16) or v>=127 and "#" or string.char(v)) end
  out:write(table.concat(line).."\n")
 end
 out:close()
end
local prev,px,py,experience
local function flags()
 local addr=cfg.fb_base_disp+4
 local key=dump_hex(a+addr,33)
 if key~=experience then
  local t={}
  for k=0,255 do if b(addr+(k//8)) & (1<<(k%8))~=0 then t[#t+1]=k end end
  log("FLAGS "..f.." "..table.concat(t,","));experience=key
 end
end
local oldobs
local function probe()
 if f==1 then
 for k=2,0x700,8 do
 local target=sp:read_u32(a+k+2)
 if (target & 0xfff)==0x9a8 or k==2 then log(string.format("JM %x %x",k,target)) end
 end
 log("TABLE "..dump_hex(a-0x374c+28,1).." "..dump_hex(a+0xb2,8).." "..dump_hex(a-0x2b72,16))
 end
 local ptr=r(-0x2694+4)
 local enemy=r(-0x226a)
 local details=string.format("ptr%x enemy%x alive%d dir%d crouch%d pose%d anim%d btn%d",ptr,enemy,r(-0x1ede),r(-0x1df6),b(-0x1deb),b(-0x1c82),r(-0x1cd6),r(cfg.btn_disp))
 if oldobs~=details then
 log("OBS "..f.." "..r(cfg.pos_x_disp)..","..r(cfg.pos_y_disp).." "..details.." "..dump_hex(ptr,32).." "..dump_hex(enemy+76,12))
 oldobs=details
 local h=sp:read_u16(r(-0x1c6a+b(-0x1c82)*6)+2*r(-0x1cd6))
 local m=r(-0x1d96)+h*58
 local z=(sp:read_u16(r(-0x1a74)+r(-0x1cd2)*2)&31)+sp:read_u8(ptr+0x26)
 local zm=r(-0x1d96+4*u(-0x2742))+z*58
 log(string.format("BOX %d %d,%d + %d,%d thrust%d H%d %s Z%d %d,%d %s",f,r(-0x1fde),r(-0x2032),r(-0x24a4),r(-0x24a8),b(-0x27b2),h,dump_hex(m+56,2),z,r(-0x1fda),r(-0x202e),dump_hex(zm,28)))

 end
end
local evfile=io.open("route_frames.csv","w")
local function tick()
 local t=now_sec();if screen:frame_number()%100==0 then screen:snapshot(string.format("f%06d.png",screen:frame_number())) end; if f>13000 or (state=="menu_move" and t>90) then log("EXPIRED"); machine:exit();return end
 if click_hold>0 then click_hold=click_hold-1;if click_hold==0 then btn1:clear_value() end end
    if state == "boot" then
        for _,wu in ipairs({{15.5,"w1"},{54.0,"start"}})do
         if t>=wu[1] and not wake_done[wu[2]] then wake_done[wu[2]]=true;press_b1(12) end
        end
        if t>=116 then
         local base=cpu.state["A5"].value
         if base>=0xD00000 and base<0xD40000 and find_mod() then
          saved_a5=base;hs_target=read_hs(base,stage_idx);state="nat_focus";mf=0
          log(string.format("[NEW_GAME] select hotspot %d",stage_idx))
         end
        end
        return
    end
    if state == "menu_move" then
        if move_cd > 0 then move_cd = move_cd - 1; return end
        local mid = sp:read_u8(saved_a5 + cfg.menu_id_disp)
        local sel = sp:read_u8(saved_a5 + cfg.menu_sel_disp)
        if mid == 0 and sel == 1 then
            press_b1(12); state = "wait_load_sub"; mf = 0
        elseif mid == 0 then
            move_tries = move_tries + 1
            local step = (move_tries <= 8) and 14 or 22
            if sel > 1 then step = -step end
            move_rel(0, step); move_cd = 16
        end
        return
    end

    if state == "wait_load_sub" then
        mf = mf + 1
        if sp:read_u8(saved_a5 + cfg.menu_id_disp) == 1 and mf >= 220 then
            if os.getenv("LW_NV") then on_enter(saved_a5);return end
            press_b1(12); state = "wait_map"; mf = 0
        end
        return
    end

    if state == "wait_map" then
        mf = mf + 1
        if mf == 260 then
            hs_target = read_hs(saved_a5, stage_idx)
            log(string.format("[NATURAL] MAP_READY enabled=[%s] target_hs=%02d slot=%02d", read_enabled_str(saved_a5), stage_idx, hs_target.slot))
            state = "nat_focus"; mf = 0
        end
        return
    end

    if state == "nat_focus" then
        mf = mf + 1
        local twx = hs_target.tx + math.floor(hs_target.tw / 2)
        local twy = hs_target.ty + math.floor(hs_target.th / 2)
        local ox = rd_s32(saved_a5, cfg.scroll_x)
        local oy = rd_s32(saved_a5, cfg.scroll_y)
        local cx = rd_s32(saved_a5, cfg.cursor_x)
        local cy = rd_s32(saved_a5, cfg.cursor_y)
        local dx = (twx - ox) - cx
        local dy = (twy - oy) - cy
        local ch = rd_s32(saved_a5, cfg.cur_hs)
        if ch == stage_idx and mf >= 18 then
            log(string.format("[PURE_NATURAL] CLICK hs=%02d", stage_idx))
            press_b1(14); state = "enter_wait"; mf = 0
        elseif mf % 3 == 1 then
            move_rel(math.max(-18, math.min(18, dx)), math.max(-18, math.min(18, dy)))
        elseif mf > 300 then
            log("NAT_FOCUS_TIMEOUT cur_hs=" .. ch)
            machine:exit(); state = "done"
        end
        return
    end

    if state == "enter_wait" then
        mf = mf + 1
        
        if mf >= 220 then
            local px = rd_s32(saved_a5, cfg.pos_x_disp)
            local py = rd_s32(saved_a5, cfg.pos_y_disp)
            if (px ~= 0 or py ~= 0) and rd_s32(saved_a5,cfg.cs_id_disp)<0 then
                on_enter(saved_a5)
            end
        end
        return
    end


 if state~="run" then return end
 f=f+1; if f%8==0 then log(string.format('PORT %d %d %d %d %d',f,mx_acc,my_acc,machine.ioport.ports[':MOUSEX']:read(),machine.ioport.ports[':MOUSEY']:read())) end
 local x,y,l=r(cfg.pos_x_disp),r(cfg.pos_y_disp),r(cfg.level_id_disp)
 evfile:write(string.format("%d,%.6f,%d,%d,%d,%d,%d,%08x,%08x\n",screen:frame_number(),now_sec(),x,y,l,r(cfg.cs_id_disp),r(cfg.game_state_disp),sp:read_u32(0x300000),sp:read_u32(0x300a00)));if f%50==0 then evfile:flush() end
 local stats="cur"..b(cfg.damage_disp-52).." lock"..b(cfg.damage_disp-28).." "..string.format("L%d d%d!%d $%d [%s] got%d/%d rf%d cs%d gs%d en%s",l,r(cfg.damage_disp),b(cfg.dead_disp),u(cfg.rubies_disp),qty(),b(cfg.got_flag_disp),r(cfg.got_item_disp),b(cfg.rubies_flag_disp),r(cfg.cs_id_disp),r(cfg.game_state_disp),read_enabled_str(a))
 local pos=string.format("%d %d,%d",f,x,y)
 if os.getenv("LW_PROBE") then probe() end;stats=stats.." menu"..b(cfg.menu_id_disp)..":"..b(cfg.menu_sel_disp);flags(); if prev~=stats then log("EV "..pos.." "..stats);prev=stats end
 if os.getenv("LW_STOP")=="1" and b(cfg.dead_disp)==1 then log("DEATH_STOP");machine:exit();return end

 if f%5==1 and (px~=x or py~=y) then log("XY "..pos.." "..b(cfg.crouch_disp).." "..r(cfg.btn_disp));px=x;py=y end
 local act=actions[i]
 if not act then
  release_btns();if j==0 then log("END "..pos.." "..stats) end
  j=j+1;if j==4 then machine:exit();state="done" end;return
 end
 local op,arg,n=table.unpack(act)
 j=j+1
 if j==1 then log("ACT "..pos.." "..op..arg) end
 local done=false
 if op=="E" then
  for k=1,20 do
   local ptr=r(cfg.damage_disp+180+4*k)
   local data=r(cfg.damage_disp+264+4*k)
   if ptr>65535 and ptr<0xe00000 and data>65535 and data<0xe00000 then
    log(string.format("SPR%d %x %x (%d,%d) %s %s",k,ptr,data,sp:read_u32(ptr+8),sp:read_u32(ptr+12),dump_hex(ptr,38),dump_hex(data,24)))
   end
  end
  done=true
 elseif op=="H" then
  stage_idx=n;hs_target=read_hs(a,n);state="nat_focus";mf=0; i=i+1;j=0;release_btns();return
 elseif op=="T" then
  local file=io.open("tools.txt","w")
  for k=0,(game=="link" and 53 or 54) do local d=(game=="link" and -0xda8 or -0xdae)+6*k;file:write(string.format("%d type%d L%d %d,%d\n",k,b(d),b(d+1),u(d+2),u(d+4))) end
  file:close();done=true
 elseif op=="P" then screen:snapshot("p"..arg..".png");done=true
 elseif op=="M" then grid();done=true
 elseif op=="V" then error("Unsupported action")
 elseif op=="G" or op=="F" then
  local dx=n-x
  if math.abs(dx)<=2 or j>=900 then done=true;if math.abs(dx)>2 then log("STALL "..pos) end
  else
   if j%2==1 then move_rel(dx>0 and 16 or -16,0) end
   if op=="F" then btn1:set_value(j%16>=1 and j%16<=7 and 1 or 0) end
  end
 else
  if j%2==1 then move_rel(op:find("R") and 16 or op:find("L") and -16 or 0,op:find("U") and -16 or op:find("D") and 16 or 0) end
  if op:find("A") then btn1:set_value(1) elseif op:find("S") then btn1:set_value((j-1)%16<8 and 1 or 0) end
  if op:find("B") then btn2:set_value(1) end
  done=j>=n
 end
 if done then i=i+1;j=0 end
 if done or (not op:find("[ASFB]")) then release_btns() end
end
_G.cb=emu.register_frame_done(function()
 local good,err=pcall(tick);if not good then log("ERROR "..err);machine:exit() end
end)











