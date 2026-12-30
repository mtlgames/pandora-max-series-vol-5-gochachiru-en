# Disc, EXE, and memory map

All addresses are for `SLPS_029.44` (`rom.sha1`: `.bin` SHA-1 `04f3bbfaa0ea844ae39485bfe29817b69ebaecab`).

## Prior work
- **verified** (web search across romhacking/translation sources, 2026-12-31): no earlier English, Korean, Chinese, or
  Spanish fan translation patch or public extraction tool exists for *Pandora Max Series Vol. 5: Gochachiru*
  (`SLPS-02944` Limited Edition / `SLPS-02945` Standard Edition).
- Shares the Vol. 4 (*Catch! Kimochi Sensation*) engine family: an uncompressed PS-X EXE (`SLPS_029.44` at
  `0x80138000`) and a single flat, uncompressed, sector-addressed archive `DATA00.DAT` indexed directly by VM bytecode,
  with native proportional 2bpp VWF fonts.

## Disc layout
One Mode 2/2352 data track, volume `GOCYACHIRU`, ten files in the root.

Size `392,273,616` bytes, CRC-32 `daba0895`, MD5 `7a0c0afcb29846f78dde13426c57111f`, SHA-1
`04f3bbfaa0ea844ae39485bfe29817b69ebaecab` (not yet compared against Redump; noted in `docs/status.md`).

- **verified** (`tests/test_identity.py`, `tests/test_build.py`): `dumpsxiso` + `mkpsxiso` 2.30 with no edits produces
  a byte-identical `.bin`, and an edited file reaches the image.
- The dump's ISO directory dates `LOGO.STR` `2018-08-10`, all other files `2000` (same mastering oddity as Vol. 4).

The EXE's file tables (`0x80181958` for STR movies and `0x801819ac` for `DATA00.DAT`, initialized via `CdSearchFile`
wrapper `0x80155398` from `0x8013a028`) reference seven disc files (`\DATA00.DAT`, `\LOGO.STR`, `\OPING.STR`,
`\ENDING.STR`, `\CHIRU.STR`, `\ONI.STR`, `\DKG.STR`); `ZTRACK.DAT` is not referenced. The EXE also holds cross-game
memory-card save prefixes `BISLPS-02391` (Vol. 1), `BISLPS-02551` (Vol. 2), `BISLPS-02637` (Vol. 3), `BISLPS-02712`
(Vol. 4), and its own save prefix `BISLPS-02945D` (shared with Standard Edition `SLPS-02945`).

| File | Extracted size | Format / Role | Status |
|---|---|---|---|
| `SYSTEM.CNF` | 65 B | Boots `SLPS_029.44` | **verified** |
| `SLPS_029.44` | 339,968 B (`0x53000`) | Uncompressed PS-X EXE (load `0x80138000`, `t_size 0x52800`, entry `0x80164084`, `$gp 0x8018a230`, stack `0x801ffff0`) | **verified** (header + disassembly) |
| `DATA00.DAT` | 161,921,024 B (79,063 × 2048 B sectors) | Uncompressed archive holding all scripts, fonts, VRAM/TIM graphics, VAB/SEQ audio, and animation assets (`docs/re/archives.md`) | **verified** (BFS walk + live emulator load hook) |
| `LOGO.STR` | 4,092,672 B (1,752 × 2336 B sectors) | Pandora Box Creative Office animated logo: 320×240, 350 frames (1,532 video + 219 audio + 1 pad). English only | **verified** (STR parse + frame sheet) |
| `OPING.STR` | 32,704,000 B (14,000 × 2336 B sectors) | Opening movie: 320×240, 1,400 frames (12,250 video + 1,750 audio). Contains `ごちゃちる` title logo and `工事中` sign; no lyric subtitles | **verified** (STR parse + frame sheet) |
| `ENDING.STR` | 44,514,816 B (19,056 × 2336 B sectors) | Ending staff roll / credits movie: 320×240, 3,810 frames (16,669 video + 2,382 audio + 5 pad). Scrolling Japanese credits burnt into right half | **verified** (STR parse + frame sheet) |
| `CHIRU.STR` | 24,761,600 B (10,600 × 2336 B sectors) | *Chiru-chan Drawing Song* (`チルちゃん絵描き歌`): 320×224, 1,060 frames (9,275 video + 1,325 audio). Burnt-in title card and hiragana lyrics | **verified** (STR parse + frame sheet) |
| `ONI.STR` | 35,040,000 B (15,000 × 2336 B sectors) | *ONI Zero ~Fukkatsu~* promo trailer: 256×192, 3,000 frames (13,125 video + 1,875 audio). Burnt-in vertical Japanese narration & character calligraphy | **verified** (STR parse + frame sheet) |
| `DKG.STR` | 31,470,592 B (13,472 × 2336 B sectors) | *Dragon Knights Glorious* promo trailer: 320×240, 1,347 frames (11,787 video + 1,684 audio + 1 pad). Burnt-in Japanese promo captions & `定価1980円` | **verified** (STR parse + frame sheet) |
| `ZTRACK.DAT` | 27,648,000 B | End padding (0 non-`0xFF` bytes across entire file) | **verified** (full-file byte scan) |

## Boot timeline (**verified** via PCSX-Redux runs `work/qa/smoke` and `work/recon/emu_verify`)
- Frames `0..~1000`: black / BIOS / init (`DATA00.DAT` boot loads: font `sec 82`, global UI `sec 79056`/`79006`/`79039`, system scripts `sec 3793`/`79040`/`0`/`79041`/`78974`).
- Frames `~1000..1600`: `LOGO.STR` (Pandora Box Creative Office logo).
- Frames `~2200..3000`: Title screen animation (`VRAM sec 63925` + `63996`): `PANDORA MAX SERIES Vol.5`, `ごちゃちる` logo, two signboards (`はじめから` left, `つづきから` right), `© PANDORA BOX`. Times out to black near frame 5000.
- `tools/routes/title.txt` (Start every ~400 frames from frame 1500, then Circle): skips to title menu, opens Data Load screen (`sec 31712`, `VRAM sec 37821`) showing `データロード`, `SLOT1`/`SLOT2`, and a bottom dialogue box drawn by `op 0x30` (`使用するメモリーカード差込口を選択して下さい。`).

## PS1 RAM memory map (**verified** via disassembly of `0x80164084`, `0x80139d9c`, `0x801457a4`)

| RAM range | Size | Purpose |
|---|---|---|
| `0x80010000 .. 0x8004ffff` | `0x40000` (256 KB) | Dedicated fixed font load buffer (returned by `0x801457a4`; live-verified `LOAD_FIXED dst=80010000 sec=82 cnt=70`) |
| `0x80050000 .. 0x80137fff` | `0xe8000` (928 KB) | Main dynamic heap (`init_heap(0x80050000, 0x000e8000, 0x80)` at `0x80139da8..0x80139db8`) |
| `0x80138000 .. 0x8017fddb` | `0x47ddc` (~287 KB) | Main EXE `.rodata` + `.text` (uncompressed; file offset `0x800 + (addr - 0x80138000)`) |
| `0x8017fddc .. 0x8018194f` | `0x1b74` (7,028 B) | Embedded root stub (`0x8017fddc`, 4 B) + boot VM script (`0x8017fde4`, `0x1b6c` = 7,020 B; pointers at `0x80181950`/`0x80181954`) |
| `0x80181950 .. 0x8018a2df` | `0x8990` (~34 KB) | EXE `.data` / `.sdata` (`$gp = 0x8018a230`): file tables (`0x80181958`, `0x801819ac`), VM opcode table (`0x801819c4`), `^N02` nickname table (`0x80181c7c`), SJIS lead table (`0x80181b54`), SPU/math tables, `sub 0x1d` default names (`0x8018a298..0x8018a2df`) |
| `0x8018a2e0 .. 0x801ff2df` | `0x75000` (~468 KB) | Main EXE `.bss` (zeroed at `0x80164084..0x801640a0`): VM task/script/asset/var slots (`0x801a1d40`, `0x801a1fd8`, `0x801a2d38`), player/imported name slots (`0x801b3cb8..`), audio slots (`0x801b5578`), font index & VRAM glyph cache (`0x801b7038..`) |
| `0x801ff2e0 .. 0x801ffff0` | — | Stack (`_stacksize` set at startup; header sets `sp = 0x801ffff0`) |

### Free space candidates (for Phase 5+ code/data patches)
- **Disc space (verified):** `DATA00.DAT` sector offsets are 24-bit (`0..16,777,215` sectors) and `ZTRACK.DAT` alone is 27.6 MB of `0xFF` padding; growing `DATA00.DAT` (by appending resized scripts/fonts/VRAMs or repacking sequentially) has >100 MB of free CD space.
- **RAM space (candidates — verify with xrefs + write watch before using):**
  - The largest font file on disc (`sec 854`/`37906`, 119 sectors = 243,712 B) fits inside the 256 KB fixed buffer `0x80010000..0x8004ffff`, leaving ~12 KB at `0x8004c000..0x8004ffff` (verify max font size after Phase 5 English edits before claiming).
  - Alternatively, shrinking the heap top (`0x80139dac..0x80139db0`: `0x000e8000` -> e.g. `0x000e4000`, reserving 16 KB at `0x80134000..0x80137fff`) after verifying peak heap usage across a full tour, or reusing dead PC-host dev stubs (`0x80146940`/`0x80146948`). Because native proportional VWF is already built into `op 0x30`, any Phase 5 ASM hook (such as 1-byte ASCII support) will be tiny (<1 KB).
