# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon: not started. Last build: unpatched, equal to the dump (2026-12-31).
- **Done:** phase 0: repo wired (hooks, `rom.sha1`, build, check), tools fetched, emulator selfcheck passes on the
  original disc (boot, scripted input, Lua), guard hook blocks the canary in-session. Disc unpack + repack is already
  byte-identical (`tools/build.py --identity`, `tests/test_identity.py`).
- **Next:** phase 1. Start from `docs/re/disc.md`: find how the EXE indexes `DATA00.DAT`, then compression, text encoding
  and font. Read the sibling repos' `docs/re/` (Vol. 1-4) first for shared engine findings. Search for earlier English
  patches and documentation (not done yet). `tools/routes/title.txt` reaches the first Japanese message box.
- **Open bugs:** none.
- **Not verified:** keyboard input in the PCSX-Redux window (unattended run; the test needs the desktop's focus; scripted
  input works); the dump's hash against Redump (hashes in `docs/re/disc.md`; one file on it is dated 2018).
- **Waiting on the user:** nothing holds up the work. When convenient: open `tools/pcsx/pcsx-redux.exe`, load the disc and
  check the keyboard moves the menus; compare the dump's hashes with Redump.
