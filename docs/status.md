# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build next. The last build is the unpatched identity image (2026-12-31).
- **Done:**
  - phase 0: repo wired (hooks, `rom.sha1`, build, check), tools fetched, emulator selfcheck passes, guard hook blocks
    canary, identity build passes (`tests/test_identity.py`).
  - phase 1: full research & recon verified and documented in `docs/re/` (`disc.md`, `archives.md`, `text.md`,
    `graphics.md`). Verified no earlier English patch/tools, no compression, `DATA00.DAT` sector-addressed `DataRef`
    engine (3,499 BFS blocks / 98.55% of 79,063 sectors; all 52 gaps and 8 stale `sec 32270` debug-menu overlaps
    explained), native proportional 2bpp VWF text engine (`op 0x30`, 20 `^` control codes incl. Vol. 5's `^Gxx`/`^Rxx`
    and `sub 0x1d` `^Nxx`-tracking `strcat`, 6 font files, 30,580 unique JP strings across 457 scripts + 3 EXE name
    clusters), live-verified in PCSX-Redux (`work/recon/emu_verify/log.txt`), and 100% graphics survey across all
    1,005 `VRAM` packs (4,752 non-empty unique TIMs) + all 6 `.STR` movies.
  - phase 2: full debug tool (`tools/debug/`), no `--debugger` required.
    - `tools/debug/warp.lua` + `tools/debug/scenes.tsv`: 53 cold-boot warps covering title, pause/options/item menus,
      all 3 save/load UIs, Data Convert, Name Entry, Location Warp, Game Over, Credits (`ENDING.STR`), all 4 district
      maps, story/shops/village hubs, all 10 minigames, all 4 Vol. 1–4 crossover scenarios & bonus launchers, Sound
      Test, Card Book, Gallery, Info Corner, and promo trailers. All 53/53 pass `scene_states.py regen` with proof shots
      and savestates in `work/states/`.
    - `tools/debug/save.py` + `tools/debug/save_layout.md` + `tests/test_save.py`: captures real game-written base save
      `work/saves/base.mcd` (`BISLPS-02945CHIRU_00`, 1,031-word 32-bit payload checksum at `block+0x200` + MC frame
      XORs), edits fields (`G[0..127]`, `F[0..19]`, flags, names, options), and generates 4 boot-checked fixtures
      (`case_village.mcd`, `case_downtown.mcd`, `case_residential.mcd`, `case_custom_name.mcd`); 4/4 pass
      `scene_states.py --sav-cases` with `--sav-flag 0x801a2038=0x32`.
    - `tools/debug/string_viewer.lua` + `tools/debug/view_strings.py`: renders any script strings through the real
      `op 0x30` dialogue box (`HOST='chiru'` wood-branch box or `HOST='dkg'` full-kanji font `sec 854`), logs `TEXT <id>`
      for `textcover.py`, and builds 2× zoomed contact sheets (`work/qa/viewer_check/sheet.png`, 8/8 verified).
  - Phase 3 passed `python -X utf8 tools/build.py --identity`. A separate fresh unpack and repack matched
    both the dump and `build/identity.bin` byte for byte across all 392,273,616 bytes
    (SHA-1 `04f3bbfaa0ea844ae39485bfe29817b69ebaecab`). The 3,200-frame cold-boot smoke test on
    `build/identity.cue` passed in PCSX-Redux (`work/qa/identity-smoke/`).
  - Phase 4 passed `python -X utf8 tools/extract.py --check` against the SHA-1 checked original. The 505
    JSON banks cover 71,254 records (3,623,106 bytes) from 1,093 scanned scripts and the EXE. There are
    51,944 translation targets and 19,310 data rows. See `docs/re/text.md` for pointer and slot semantics.
- **Next:** Choose the English encoding and font strategy, then build and cold-boot an ID marker image.
  Verify the pool candidates, name-entry grids, save titles, runtime staging limits and two-byte-aligned help
  pages in game. Measure each box with proof shots and set the phase 5 width check before translation.
- **Open bugs:** none.
- **Not verified:** keyboard input in the PCSX-Redux window (unattended run; the test needs the desktop's focus; scripted
  input works); the dump's hash against Redump (hashes in `docs/re/disc.md`; `LOGO.STR` is dated 2018).
- **Waiting on the user:** nothing holds up the work. When convenient: open `tools/pcsx/pcsx-redux.exe`, load the disc and
  check the keyboard moves the menus; compare the dump's hashes with Redump.
