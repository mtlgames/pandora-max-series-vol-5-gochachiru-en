-- In-game op 0x30 string viewer for Pandora Max Series Vol. 5: Gochachiru (SLPS-02944).
-- Cold-boots directly into Chiru's House (sec 31731, main wood-branch dialogue box, font sec 82)
-- or DKG Crossover (HOST='dkg', sec 1040, full-kanji font sec 854), skipping LOGO.STR & Title,
-- waits for the real op 0x30 dialogue window to open and pause on ^L, then injects each string
-- from VIEW_LIST (a Lua file returning { { id = "...", shot = "...", hex = "..." }, ... }) into
-- the window's active buffer, lets the game's own op 0x30 VWF renderer draw it, shoots each page,
-- and logs "TEXT <id>" for textcover.py. No --debugger required (runs at full headless speed).
--
-- Driven by tools/debug/view_strings.py:
--   python -X utf8 tools/debug/view_strings.py --rom build/gochachiru_en.cue --out work/qa/viewer_check --sec 72939 --limit 8

local mem = PCSX.getMemPtr()

local function peek(a) return mem[a % 0x200000] end
local function poke(a, v) mem[a % 0x200000] = v % 256 end
local function r16(a)
  local o = a % 0x200000
  return mem[o] + mem[o + 1] * 256
end
local function r32(a)
  local o = a % 0x200000
  return mem[o] + mem[o + 1] * 256 + mem[o + 2] * 65536 + mem[o + 3] * 16777216
end
local function w16(a, v)
  local o = a % 0x200000
  mem[o]     = v % 256
  mem[o + 1] = math.floor(v / 256) % 256
end
local function w32(a, v)
  local o = a % 0x200000
  mem[o]     = v % 256
  mem[o + 1] = math.floor(v / 256) % 256
  mem[o + 2] = math.floor(v / 65536) % 256
  mem[o + 3] = math.floor(v / 16777216) % 256
end

local BOOT_BASE       = 0x8017fde4
local BOOT_SIZE       = 0x00001b6c
local TASK_LIST_HEAD  = 0x8018a2e4
local GFLAG_BASE      = 0x801a1eb8
local GMASK_BASE      = 0x801b3e88
local NAME_FAMILY     = 0x801b3cb8

-- Host scene selection (default: chiru_house sec 31731; optional HOST='dkg' sec 1040 for full-kanji font 854)
local HOSTS = {
  chiru = { dref = 0x1c007bf3, min_frame = 1850 },
  dkg   = { dref = 0x2a000410, min_frame = 1850 },
}
local host_key = (HOST ~= nil and HOST ~= "") and HOST or "chiru"
local host = HOSTS[host_key]
if not host then error("string_viewer.lua: unknown HOST " .. tostring(host_key)) end

-- Window struct offsets (verified in docs/re/text.md & disassembly of 0x80159e80..0x8015c988)
local WIN_FLAGS      = 0x34    -- u16: bit 4 (0x10)=wait btn, bit 6 (0x40)=wait frames, bit 8 (0x100)=^L clear, bit 9 (0x200)=^M newline
local WIN_CURSOR     = 0x1040  -- u32: 2-byte step cursor into current string
local WIN_STR_PTR    = 0x108c  -- u32: RAM pointer to active string
local WIN_SPEED      = 0x1098  -- u16: typing speed (0xffff = instant)
local WIN_DELAY      = 0x109c  -- u16: frame delay counter
local WIN_WAIT_F     = 0x10a4  -- u8:  ^wxx wait-frames counter

if not VIEW_LIST or VIEW_LIST == "" then
  error("string_viewer.lua: set --var \"VIEW_LIST='path/to/list.lua'\"")
end
local ITEMS = dofile(VIEW_LIST)
if #ITEMS == 0 then error("string_viewer.lua: empty VIEW_LIST") end

local function hex_to_bytes(h)
  local t = {}
  for i = 1, #h, 2 do
    t[#t + 1] = tonumber(h:sub(i, i + 1), 16)
  end
  return t
end

local function write_bytes(addr, bytes)
  local o = addr % 0x200000
  for i = 1, #bytes do
    mem[o + i - 1] = bytes[i]
  end
  mem[o + #bytes] = 0
end

local function find_dialogue_window()
  local cur = r32(TASK_LIST_HEAD)
  local guard = 0
  while cur >= 0x80010000 and cur < 0x80200000 and guard < 64 do
    local win = r32(cur + 0x64)
    if win >= 0x80010000 and win < 0x80200000 then
      local sptr = r32(win + WIN_STR_PTR)
      if sptr >= 0x80010000 and sptr < 0x80200000 and (r16(win + WIN_FLAGS) & 0x10) ~= 0 then
        return win, sptr
      end
    end
    cur = r32(cur + 0x70)
    guard = guard + 1
  end
  return nil, nil
end

local boot_patched = false
local state_written = false
local active_win = nil
local str_buf = nil
local idx = 1
local phase = "boot"   -- "boot" -> "inject" -> "wait_draw" -> "settle" -> "done"
local wait_until = 0
local logged = {}

L.on_frame(function(n)
  -- Boot directly into host scene skipping LOGO.STR & Title
  if not boot_patched and r32(BOOT_BASE) == BOOT_SIZE then
    w32(BOOT_BASE + 0x0040, 0x00000004)
    w32(BOOT_BASE + 0x0044, 0x00000048)
    w32(BOOT_BASE + 0x0068, 0x00000004)
    w32(BOOT_BASE + 0x006c, 0x000000f8)
    w32(BOOT_BASE + 0x012c, 0)
    w32(BOOT_BASE + 0x0130, host.dref)
    boot_patched = true
  end
  if boot_patched and not state_written and peek(NAME_FAMILY) ~= 0 then
    if host_key == "chiru" then
      for a = GFLAG_BASE, GFLAG_BASE + 0xff do poke(a, 0xff) end
      for a = GMASK_BASE, GMASK_BASE + 0x4f do poke(a, 0xff) end
    end
    state_written = true
  end

  if phase == "boot" then
    if state_written and n >= host.min_frame then
      local win, sptr = find_dialogue_window()
      if win then
        active_win = win
        str_buf = sptr
        phase = "inject"
        L.log(string.format("VIEWER_READY frame=%d host=%s win=0x%08x buf=0x%08x items=%d", n, host_key, win, sptr, #ITEMS))
        L.log(string.format("WINDOW x=%d y=%d w=%d h=%d pc=%d pl=%d", r16(win+12), r16(win+14),
          r16(win+0x1090), r16(win+0x1092), peek(win+0x10a0), peek(win+0x10a1)))
      end
    end
    return
  end

  if phase == "inject" then
    if idx > #ITEMS then
      phase = "done"
      L.log("VIEWER_DONE shown=" .. tostring(#ITEMS) .. " frame=" .. tostring(n))
      L.stop()
      return
    end
    local it = ITEMS[idx]
    if it.x then
      w16(active_win+12, it.x)
      w16(active_win+14, it.y)
      w16(active_win+0x1090, it.w)
      w16(active_win+0x1092, it.h)
      poke(active_win+0x10a0, it.pc)
      poke(active_win+0x10a1, it.pl)
    end
    -- Prepend "^l^C808080^b" (clear box, reset default color & dim tint) and append "^L" (pause) + NUL
    local payload = hex_to_bytes("5e6c5e433830383038305e62" .. it.hex .. "5e4c")
    write_bytes(str_buf, payload)
    w32(active_win + WIN_STR_PTR, str_buf)
    w32(active_win + WIN_CURSOR, 0)
    w16(active_win + WIN_SPEED, 0xffff)
    w16(active_win + WIN_DELAY, 0)
    poke(active_win + WIN_WAIT_F, 0)
    -- Clear wait-button (bit 4), wait-frames (bit 6), ^L (bit 8), ^M (bit 9)
    local fl = r16(active_win + WIN_FLAGS)
    w16(active_win + WIN_FLAGS, fl & (~0x0350))
    wait_until = n + 2
    phase = "wait_draw"
    return
  end

  if phase == "wait_draw" then
    -- Fast-forward any ^wxx frame waits inside the string
    if (r16(active_win + WIN_FLAGS) & 0x40) ~= 0 then
      poke(active_win + WIN_WAIT_F, 1)
    end
    if n >= wait_until and ((r16(active_win + WIN_FLAGS) & 0x10) ~= 0 or n >= wait_until + 45) then
      -- Wait 3 frames for PS1 double-buffered GPU display list to present newly drawn glyphs (shot = false: no picture)
      wait_until = ITEMS[idx].shot == false and n or n + 3
      phase = "settle"
    end
    return
  end

  if phase == "settle" then
    if n >= wait_until then
      local it = ITEMS[idx]
      if it.shot ~= false then L.shot(it.shot or string.format("s%04d", idx)) end
      L.log(string.format("MEASURE %s x=%d y=%d count=%d flags=%d", it.id, r16(active_win+0x1094),
        r16(active_win+0x1096), r32(active_win+0x1044), r16(active_win+WIN_FLAGS)))
      for _, text in ipairs(it.texts or { it.id }) do  -- texts: the disc addresses this page starts (tools/cover.py)
        if not logged[text] then
          L.log("TEXT " .. text)
          logged[text] = true
        end
      end
      idx = idx + 1
      phase = "inject"
    end
  end
end)
