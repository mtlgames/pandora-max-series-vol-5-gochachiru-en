# Disc

One Mode 2 data track, volume `GOCYACHIRU`, ten files, all in the root. Boot file `SLPS_029.44` (339968 bytes; header:
load 0x80138000, entry 0x80164084, text size 0x52800, stack 0x801FFFF0).

Size 392273616 bytes, CRC-32 daba0895, MD5 7a0c0afcb29846f78dde13426c57111f, SHA-1
04f3bbfaa0ea844ae39485bfe29817b69ebaecab. Not compared with Redump.

- **verified** (`tests/test_identity.py`, `tests/test_build.py`): dumpsxiso + mkpsxiso 2.30 with no edits gives the dump
  back byte for byte, and an edited file reaches the image.
- **verified** (shots of the original disc, no input): black until about frame 1000, Pandora Box logo at 1000-1600,
  title animation from about 2200, title menu by about 3000, black again at 5000 (title timed out).
- **verified** (same shots): title screen text is the logo ごちゃちる, a series line above it, two signboards (はじめから
  left, つづきから right) and `© PANDORA BOX`. Whether these are sprites, a TIM or part of a movie is not checked.
- **verified** (`tools/routes/title.txt`: Start every ~400 frames from frame 1500): Start skips to the title menu, then opens a
  データロード screen (memory card slots 1 and 2, a message box with Japanese text at the bottom).
- The dump's directory dates `LOGO.STR` 2018-08-10, all other files 2000. Cause unknown (a wrong clock at mastering, or an
  altered dump). Vol. 4 has the same oddity on its logo movie.

The EXE names seven files (`\DATA00.DAT`, `\LOGO.STR`, `\OPING.STR`, `\ENDING.STR`, `\CHIRU.STR`, `\ONI.STR`, `\DKG.STR`),
not `ZTRACK.DAT`. It also holds the save names `BISLPS-02391`, `-02551`, `-02637`, `-02712` (**guess**: it looks for saves
of Vol. 1-4; -02712 is Vol. 4's id) and `BISLPS-02945D` (**guess**: its own save, though the disc is -02944).

Sizes in bytes as dumpsxiso extracts them. Roles are **guesses** from the names.

| File | Size | Guess |
|---|---|---|
| DATA00.DAT | 161921024 | archive with everything else: scripts, graphics, sound. Starts with u32/u16 values, not with a TIM or a plain offset list |
| LOGO.STR | 4092672 | company logo movie |
| OPING.STR | 32704000 | opening movie |
| ENDING.STR | 44514816 | ending movie |
| CHIRU.STR | 24761600 | movie, content unknown |
| ONI.STR, DKG.STR | 35040000, 31470592 | movies; trailers for other Pandora Box games? (Vol. 3 has a `DKG.STR` trailer with burned-in Japanese text) |
| ZTRACK.DAT | 27648000 | end padding |
