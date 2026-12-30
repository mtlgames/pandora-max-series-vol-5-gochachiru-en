# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool: not started. Last build: unpatched, equal to the dump (2026-12-31).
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
- **Next:** phase 2 (Debug tool). Build `tools/debug/warp.lua`, `tools/debug/scenes.tsv`, string viewer, and save
  editor using the `BOOT` (`0x8017fde4`) / `sec 78970` (51 top-level modes) / `sec 32336` (250 scenario scripts) hub
  layout and `0x8013cd10` / `0x80159538` hook points documented in `docs/re/archives.md` and `docs/re/text.md`.
- **Open bugs:** none.
- **Not verified:** keyboard input in the PCSX-Redux window (unattended run; the test needs the desktop's focus; scripted
  input works); the dump's hash against Redump (hashes in `docs/re/disc.md`; `LOGO.STR` is dated 2018).
- **Waiting on the user:** nothing holds up the work. When convenient: open `tools/pcsx/pcsx-redux.exe`, load the disc and
  check the keyboard moves the menus; compare the dump's hashes with Redump.
