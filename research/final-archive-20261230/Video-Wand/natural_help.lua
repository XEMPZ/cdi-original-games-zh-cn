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

local game       = "wand"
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
 return table.concat(t,",")
end
local function grid()
 local p,w,h=r(cfg.map_ptr_disp),r(cfg.map_w_disp),r(cfg.map_w_disp+8)
 log("GRID "..p.." "..w.." "..h)
 if w>1000 or w<8 then return end
 local out=io.open("room"..r(cfg.level_id_disp)..".txt","w")
 for y=0,math.min(h>=60 and h-1 or math.floor(17280/w)-1,199) do
  local line={}
  for x=0,w-1 do local v=b(p-a+y*w+x);line[#line+1]=(v==0 and " " or v<32 and string.format("%x",v%16) or v>=127 and "#" or string.char(v)) end
  out:write(table.concat(line).."\n")
 end
 out:close()
end
local prev,px,py
local file=io.open("frame.csv","w")
local log2=io.open("voice.csv","w")
local function tick()
 local n=screen:frame_number()
 if n>2750 then
 local p=saved_a5 or 0xd03788
 file:write(string.format("%d,%.6f,%08x,%08x,%x,%x,%d,%d,%x,%x\n",n,now_sec(),sp:read_u32(0x300000),sp:read_u32(0x300a00),p,mod_base or 0,sp:read_u8(p+cfg.menu_id_disp),sp:read_u8(p+cfg.menu_sel_disp),sp:read_u32(p+cfg.fb_base_disp),cpu.state["PC"].value))
 if n%100==0 then file:flush() end
 local ft=sp:read_u32(p-6680)
 if ft>0x30000 and ft<0x7d000 then
 local next=sp:read_u32(p-14130)
 log2:write(string.format("%d,%x,%x,%d,%d,%d,%x,%d,%d,%08x,%08x,%08x\n",n,ft,sp:read_u32(p-8740),sp:read_u32(p-11274),sp:read_u32(p-11278),sp:read_u8(p-9176),next,sp:read_u8(next-1),sp:read_u8(ft+4826),sp:read_u32(0x30ad0+9*416+188),sp:read_u32(0x490d0+9*416+188),sp:read_u32(ft+4096)))
 end
 if n%30==0 then screen:snapshot(string.format("f%06d.png",n)) end
 if false then
  local f=io.open("planes"..n..".dat","wb")
  for _,b0 in ipairs({0,0x200000}) do
   for k=b0,b0+524287,4 do f:write(string.pack(">I4",sp:read_u32(k))) end
  end
  f:close()
 end
 end
 local t=now_sec()
 if click_hold>0 then click_hold=click_hold-1;if click_hold==0 then btn1:clear_value() end end
    if state == "boot" then
        for _, wu in ipairs({{15.5, "w1"}, {30.0, "w2"}, {42.0, "w3"}}) do
            if t >= wu[1] and not wake_done[wu[2]] then wake_done[wu[2]] = true; press_b1(12) end
        end
        if t >= 56.0 then
            local a5 = cpu.state["A5"].value
            if a5 >= 0xD00000 and a5 < 0xD40000 and find_mod() then
                saved_a5 = a5; state = "menu_move"; move_cd = 0; move_tries = 0
            end
        end
        return
    end

    if state == "menu_move" then
        if move_cd > 0 then move_cd = move_cd - 1; return end
        local mid = sp:read_u8(saved_a5 + cfg.menu_id_disp)
        local sel = sp:read_u8(saved_a5 + cfg.menu_sel_disp)
        if mid == 0 and sel == 5 then
            press_b1(12); state = "wait_load_sub"; mf = 0
        elseif mid == 0 then
            move_tries = move_tries + 1
            local step = (move_tries <= 8) and 14 or 22
            if sel > 5 then step = -step end
            move_rel(0, step); move_cd = 16
        end
        return
    end


end
_G.hr=emu.register_frame_done(tick)
