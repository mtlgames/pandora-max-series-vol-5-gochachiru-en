-- Debug warp for Pandora Max Series Vol. 5: Gochachiru (SLPS-02944).
-- Cold-boots directly into any scene, menu, map, shop, minigame, crossover scenario,
-- Omake/gallery mode, game over, or credits by patching BOOT VM bytecode (0x8017fde4)
-- in RAM after BIOS loads SLPS_029.44, skipping LOGO.STR while preserving all boot init.
-- No --debugger required (runs at full headless speed).
--
-- Usage:
--   python -X utf8 tools/skill.py emu.py build/gochachiru_en.cue --out work/qa/warp \
--       --script tools/debug/warp.lua --var "SCENE='prologue'" --frames 1500 --smoke
--
-- Options (--var NAME=1):
--   GOD=1    Keep minigame/mode timers/counters topped up (where applicable)
--   NOENC=1  Reserved (no random encounters in this title)
--   FAST=1   Instant text speed (0x801b3e76 = 0xFFFF)
--
-- Compatible with scene_states.py regen (SCENE_FLAG / SCENE_VAL -> SCENE_OK / SCENE_FAIL)
-- and --sav-cases (no SCENE -> runs cheats + flag monitor only, no warp).

local mem = PCSX.getMemPtr()

local function peek(a)
  return mem[a % 0x200000]
end
local function poke(a, v)
  mem[a % 0x200000] = v % 256
end
local function r32(a)
  local o = a % 0x200000
  return mem[o] + mem[o + 1] * 256 + mem[o + 2] * 65536 + mem[o + 3] * 16777216
end
local function w32(a, v)
  local o = a % 0x200000
  mem[o]     = v % 256
  mem[o + 1] = math.floor(v / 256) % 256
  mem[o + 2] = math.floor(v / 65536) % 256
  mem[o + 3] = math.floor(v / 16777216) % 256
end
local function w16(a, v)
  local o = a % 0x200000
  mem[o]     = v % 256
  mem[o + 1] = math.floor(v / 256) % 256
end

-- Key verified RAM addresses (docs/re/disc.md, docs/re/archives.md, docs/re/text.md)
local BOOT_BASE       = 0x8017fde4  -- Embedded boot VM script (word 0 = 0x00001b6c)
local BOOT_SIZE       = 0x00001b6c
local TASK_LIST_HEAD  = 0x8018a2e4  -- Active VM task linked list head
local SCRIPT_SLOTS    = 0x801a1d40  -- op 0x09 sub 1 loaded script pointer table
local GFLAG_BASE      = 0x801a1eb8  -- 0x100 B global bitflags
local GVAR_BASE       = 0x801a2038  -- 128 x int16 global variables G[0..127] (G[2] = money)
local NAME_FAMILY     = 0x801b3cb8  -- Protagonist family name (non-zero once op 0x31 sub 0x10 finishes)
local TEXT_SPEED_ADDR = 0x801b3e76  -- u16 message speed (0xFFFF = instant)
local GMASK_BASE      = 0x801b3e88  -- 20 x u32 global bitmasks F[0..19]

local MASTER_HUB_SIZE = 3464        -- sec 78970 byte_size

-- Scene definitions:
--   boot_target : byte offset in BOOT to jump to at +0x0068 (nil = normal Title at +0x0068)
--   dref        : optional DataRef loc ((cnt<<24)|sec) replacing BOOT's Master Hub slot (+0x012c)
--   hub_goto    : optional byte offset in sec 78970 to jump to at +0x00cc (when dref == nil)
--   unlock      : true -> set global unlock bitmasks/flags + money after boot init
--   expect_size : byte_size (word 0) of target script; warp confirms active in VM task list
--   script_patch: optional { {off, w0, w1}, ... } applied once target script loads
local SCENES = {
  help                 = { boot_target = 0x00f8, dref = 0x02009574, expect_size = 2114 },
  -- Core menus & system screens
  title                = { boot_target = nil,    expect_size = 64820 },
  pause_menu           = { boot_target = 0x00f8, dref = 0x04007c8f, unlock = true, expect_size = 7020 },
  options              = { boot_target = 0x00f8, dref = 0x040128d2, expect_size = 6412 },
  item_menu            = { boot_target = 0x00f8, dref = 0x120128a3, unlock = true, expect_size = 35452 },
  saveload             = { boot_target = 0x00f8, dref = 0x0e007be0, expect_size = 28144 },
  save_screen          = { boot_target = 0x00f8, dref = 0x0f0128b5, expect_size = 29132 },
  saveload_dkg         = { boot_target = 0x00f8, dref = 0x0d00cb2b, expect_size = 25608 },
  saveload_catch       = { boot_target = 0x00f8, dref = 0x0e007e76, expect_size = 27648 },
  data_convert         = { boot_target = 0x00f8, dref = 0x0e007e42, expect_size = 27476 },
  name_entry           = { boot_target = 0x00f8, dref = 0x14009e60, expect_size = 39348 },
  location_warp        = { boot_target = 0x00f8, dref = 0x03012e0c, unlock = true, expect_size = 5956 },
  gameover_jp          = {
    boot_target = 0x00f8, dref = 0x1f009ebe, expect_size = 62144,
    script_patch = { { 0x004c, 0x00000004, 0x00004004 } },  -- jump straight to Catch! Game Over (VRAM 33041)
  },
  credits              = { boot_target = 0x020c, expect_size = 620 },

  -- Town / District maps (via Master Hub sec 78970 so map state globals initialize)
  map_village          = { boot_target = 0x00f8, hub_goto = 0x020c, expect_size = 10064 },
  map_downtown         = { boot_target = 0x00f8, hub_goto = 0x0858, expect_size = 10000 },
  map_residential      = { boot_target = 0x00f8, hub_goto = 0x075c, expect_size = 8680 },
  map_butchi           = { boot_target = 0x00f8, hub_goto = 0x0358, expect_size = 20644 },

  -- Main story, village locations & shops
  prologue             = { boot_target = 0x00f8, dref = 0x2d007bb3, expect_size = 91632 },
  story_ep1            = { boot_target = 0x00f8, dref = 0x24007e17, expect_size = 73012 },
  chiru_house          = { boot_target = 0x00f8, dref = 0x1c007bf3, unlock = true, expect_size = 55400 },
  shop_super           = { boot_target = 0x00f8, dref = 0x1000dc69, unlock = true, expect_size = 32328 },
  shop_antique         = { boot_target = 0x00f8, dref = 0x0b00de4d, unlock = true, expect_size = 22376 },
  village_hall         = { boot_target = 0x00f8, dref = 0x18007c77, expect_size = 47696 },
  shogo_dojo           = { boot_target = 0x00f8, dref = 0x2d007ca2, expect_size = 91212 },
  restaurant_chama     = { boot_target = 0x00f8, dref = 0x1d007cf2, expect_size = 59068 },
  sushi_shop           = { boot_target = 0x00f8, dref = 0x11007d1d, expect_size = 34160 },
  cinema               = { boot_target = 0x00f8, dref = 0x26007d2e, expect_size = 77796 },
  manga_cafe           = { boot_target = 0x00f8, dref = 0x16007d54, unlock = true, expect_size = 43452 },
  concert_hall         = { boot_target = 0x00f8, dref = 0x0d00046c, expect_size = 25536 },

  -- All Minigames
  minigame_launcher    = { boot_target = 0x00f8, dref = 0x080123ca, unlock = true, expect_size = 14828 },
  minigame_awachiru    = { boot_target = 0x00f8, dref = 0x41009ac0, expect_size = 131808 },
  minigame_foresight   = { boot_target = 0x00f8, dref = 0x2f00ebc1, expect_size = 95612 },
  minigame_foresight_rb= { boot_target = 0x00f8, dref = 0x2800d0ae, expect_size = 80212 },
  minigame_sneak_eat   = { boot_target = 0x00f8, dref = 0x1000ef87, expect_size = 31052 },
  minigame_sneak_dkg   = { boot_target = 0x00f8, dref = 0x0f000306, expect_size = 30104 },
  minigame_fishing     = { boot_target = 0x00f8, dref = 0x3b00eeae, unlock = true, expect_size = 119272 },
  minigame_quiz        = { boot_target = 0x00f8, dref = 0x09000463, expect_size = 17048 },
  minigame_butchi_job  = { boot_target = 0x00f8, dref = 0x0e007d6a, expect_size = 28056 },
  minigame_butchi_quiz = { boot_target = 0x00f8, dref = 0x0a000c39, expect_size = 19272 },

  -- Crossover scenarios (Vol. 1-4) & bonus launchers
  crossover_dkg        = { boot_target = 0x00f8, dref = 0x2a000410, expect_size = 85900 },
  crossover_shisha     = { boot_target = 0x00f8, dref = 0x2900043a, expect_size = 83196 },
  crossover_awamisa    = { boot_target = 0x1b30, expect_size = 137100 },
  crossover_rubbish    = { boot_target = 0x00f8, dref = 0x330123dd, expect_size = 103100 },
  crossover_catch      = { boot_target = 0x00f8, dref = 0x1f009ebe, expect_size = 62144 },
  scenario_hub         = { boot_target = 0x00f8, dref = 0x0c007e50, unlock = true, expect_size = 24200 },
  bonus_tina           = { boot_target = 0x00f8, dref = 0x020123db, expect_size = 2268 },
  bonus_misa           = { boot_target = 0x00f8, dref = 0x020123d9, expect_size = 2268 },

  -- Omake: Sound Test, Card Book / Encyclopedia, Gallery, Info Corner, Trailers
  sound_test           = { boot_target = 0x00f8, dref = 0x04000a52, unlock = true, expect_size = 7156 },
  card_book            = { boot_target = 0x00f8, dref = 0x0f000ca7, unlock = true, expect_size = 30460 },
  gallery_viewer       = { boot_target = 0x00f8, dref = 0x2500cb06, unlock = true, expect_size = 74800 },
  info_corner          = { boot_target = 0x00f8, dref = 0x03012eab, unlock = true, expect_size = 4908 },
  trailer_dkg          = { boot_target = 0x00f8, dref = 0x92000d56, expect_size = 297504 },
  trailer_catch        = { boot_target = 0x00f8, dref = 0xbc000b7d, expect_size = 384644 },
}

local function find_script_in_slots(want_sz)
  for i = 0, 31 do
    local base = r32(SCRIPT_SLOTS + i * 4)
    if base >= 0x80010000 and base < 0x80200000 and r32(base) == want_sz then
      return base
    end
  end
  return nil
end

local function find_task_by_size(want_sz)
  local cur = r32(TASK_LIST_HEAD)
  local guard = 0
  while cur >= 0x80010000 and cur < 0x80200000 and guard < 64 do
    local base = r32(cur + 0x60)
    if base >= 0x80010000 and base < 0x80200000 and r32(base) == want_sz then
      return cur, base
    end
    cur = r32(cur + 0x70)
    guard = guard + 1
  end
  return nil, nil
end

local function cheats()
  if FAST and peek(NAME_FAMILY) ~= 0 then
    w16(TEXT_SPEED_ADDR, 2) -- Fast message speed (0=Slow, 1=Normal, 2=Fast)
  end
  if GOD and peek(NAME_FAMILY) ~= 0 then
    w16(GVAR_BASE + 2 * 2, 30000) -- keep money high (G[2])
  end
end

if WARP_DREF then  -- any script by its place on the disc: SCENE names it, WARP_SIZE is its size word (tools/tour.py)
  SCENES[SCENE] = { boot_target = 0x00f8, dref = WARP_DREF, expect_size = WARP_SIZE, unlock = true }
end
local cfg = (SCENE ~= nil and SCENE ~= "") and SCENES[SCENE] or nil
if SCENE ~= nil and SCENE ~= "" and not cfg then
  error("warp.lua: unknown scene " .. tostring(SCENE))
end

local no_warp = (cfg == nil)
local boot_patched = false
local state_written = false
local hub_patched = false
local script_patched = false
local warped = no_warp
local last = nil

L.on_frame(function(n)
  cheats()

  if not no_warp then
    -- Stage 1: as soon as SLPS_029.44 is loaded into RAM, patch BOOT bytecode to skip LOGO.STR
    if not boot_patched and r32(BOOT_BASE) == BOOT_SIZE then
      w32(BOOT_BASE + 0x0040, 0x00000004)  -- GOTO +0x0048 (skip LOGO.STR)
      w32(BOOT_BASE + 0x0044, 0x00000048)
      if cfg.boot_target then
        w32(BOOT_BASE + 0x0068, 0x00000004)
        w32(BOOT_BASE + 0x006c, cfg.boot_target)
      end
      if cfg.dref then
        w32(BOOT_BASE + 0x012c, 0)
        w32(BOOT_BASE + 0x0130, cfg.dref)
      end
      boot_patched = true
      L.log("WARP_BOOT " .. SCENE .. " frame " .. n)
    end

    -- Stage 2: after op 0x31 sub 0x10 initializes default name/globals, apply unlocks if requested
    if boot_patched and not state_written and peek(NAME_FAMILY) ~= 0 then
      if MOVIE_ID ~= nil then
        w32(BOOT_BASE + 0x0224, MOVIE_ID)  -- 0x80180008 is in the next CD sector after BOOT_BASE; patch once fully loaded
      end
      if cfg.unlock then
        for a = GFLAG_BASE, GFLAG_BASE + 0xff do poke(a, 0xff) end
        for a = GMASK_BASE, GMASK_BASE + 0x4f do poke(a, 0xff) end
        w16(GVAR_BASE + 2 * 2, 30000) -- money G[2]
      end
      state_written = true
      L.log("WARP_STATE " .. SCENE .. " frame " .. n)
    end

    -- Optional Stage 2b: patch Master Hub (sec 78970) bytecode as soon as it lands in SCRIPT_SLOTS
    if state_written and cfg.hub_goto and not hub_patched then
      local base = find_script_in_slots(MASTER_HUB_SIZE)
      if base then
        w32(base + 0x00cc, 0x00000004)
        w32(base + 0x00d0, cfg.hub_goto)
        hub_patched = true
        L.log("WARP_HUB " .. SCENE .. " frame " .. n)
      end
    end

    -- Optional Stage 2c: patch target script as soon as op 0x09 DMA lands in SCRIPT_SLOTS
    if state_written and cfg.script_patch and not script_patched then
      local base = find_script_in_slots(cfg.expect_size)
      if base then
        for _, p in ipairs(cfg.script_patch) do
          w32(base + p[1], p[2])
          w32(base + p[1] + 4, p[3])
        end
        script_patched = true
      end
    end

    -- Stage 3: confirm target script is active in the VM task list
    if state_written and not warped then
      local _, base = find_task_by_size(cfg.expect_size)
      if base then
        if cfg.script_patch and not script_patched then
          for _, p in ipairs(cfg.script_patch) do
            w32(base + p[1], p[2])
            w32(base + p[1] + 4, p[3])
          end
          script_patched = true
        end
        warped = true
        L.log("WARP " .. SCENE .. " frame " .. n)
      end
    end
  end

  if SCENE_FLAG then
    local ok = warped and (peek(SCENE_FLAG) == SCENE_VAL)
    if ok ~= last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last = ok
    end
  end
end)
