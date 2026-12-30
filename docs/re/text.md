# Text engine, encoding, fonts, and text inventory

All findings below are **verified** by disassembling `SLPS_029.44` (`0x80158e98..0x8015e3f0`), decoding glyph bitmaps
from `DATA00.DAT` fonts, scanning all 1,082 BFS scripts + `SLPS_029.44`, and confirming live text draws in PCSX-Redux
(`work/recon/emu_verify/log.txt`: `TEXT_DRAW #1..#5` at `0x80159ef4`).

## Text engine (`op 0x30`, `0x80158fd8..0x8015da94`)
- **Single shared renderer:** all dialogue, choices, memory card messages, Data Convert prompts, shop/minigame text, and
  omake text draw through VM opcode `0x30` (`0x80158fd8`).
- **No BIOS font calls:** zero `Krom2RawAdd` (`B0:51`/`B0:53`) stubs exist in `SLPS_029.44` (**verified** by full BIOS
  stub scan).
- **Native proportional VWF is ALREADY built into the engine** (**verified** at `0x8015c944..0x8015c988`):
  - Each glyph stores its own 4-bit width (`1..15` px) and 4-bit height (`15` px) in a 2-byte header.
  - After placing a glyph sprite, `cursor_x` (`0x1094($win)`) advances by `glyph.width + (int8_t)char_spacing`
    (`0x10a0($win)`, adjustable via `^PCnnn`).
  - Line pitch is `font_height (15) + line_spacing` (`0x10a1($win)`, adjustable via `^PLnnn`).
  - Auto-wrap resets `cursor_x` and advances `cursor_y` when `cursor_x` exceeds the box width (unless `^O` disables it).
    Because auto-wrap breaks byte-wise with no English word-wrap logic, English text MUST be pre-wrapped with `^m` in
    the build.
  - Text is horizontal left-to-right. Glyphs are unpacked on demand into a 4bpp VRAM cache and drawn as GPU sprites.

## Character encoding (**verified** via `0x80158eb0`, `0x80159ee0`, `0x8015c4dc`, `0x80181b54`)
- **2-byte step:** the string cursor `0x1040($win)` is always multiplied by 2 (`sll $v1, $v1, 1` at `0x80159ee8`), so
  **every character and every control code consumes an even number of bytes** until `0x00` terminator.
- **Standard Shift-JIS** (39 lead bytes at `0x80181b54`: `0x81..0x84`, `0x88..0x9f`, `0xe0..0xea`; trail bytes
  `0x40..0xfe`, stride 191, mapped via lookup table initialized at `0x80181b7c` by `0x80158e98`).
  - **Special glyph override (verified by bitmap decode on `sec 82`):** `0x8197` (standard SJIS `＠`) is drawn as a
    **solid heart icon (`♥`, 13×15)**!
- **Custom 2-byte codes** (64-entry table copied to `0x801c5ef8` on font load, scanned at `0x8015c53c` when `lead_idx == 0xff`):
  - `0x876a`: `!?` (13–15×15)
  - `0x876b`: `!!` (10–15×15)
  - `0x8755`: `Ⅱ` (10×15)
  - `0x4c31` (`L1`): PlayStation `L1` icon (13–15×15)
  - `0x5231` (`R1`): PlayStation `R1` icon (15×15)
  - `0x2a2a` (`**`): icon/symbol (15×15)
  - `0x2d2d` (`--`): symbol (8–9×15)
  - `0xfbfc` (`髙`), `0xfab1` (`﨑`), `0x1afd`, `0xfdfd`, `0xfd00`, `0x2020`, `0xdd00`, `0xdddd`, `0xa101`.
- **Phase 5 English VWF options:**
  1. **Zero-ASM option (2-byte proportional SJIS):** all 62 fullwidth alphanumerics (`0x824f..0x829a`: `０-９`, `Ａ-Ｚ`,
     `ａ-ｚ`) and punctuation ALREADY exist in all 6 fonts with proportional widths (e.g. `sec 82`: `Ａ`=11px, `ａ`=9px,
     `！`=4px). Replacing those glyphs in the fonts gives crisp proportional English with zero EXE patches, though
     strings stay 2 bytes/char and fixed 16-byte name slots hold 8 chars.
  2. **1-byte ASCII hook (evaluate in Phase 5):** patching `0x80159ee0`/`0x8015bd00` to advance by 1 byte for
     `0x20..0x7e` (while keeping `^` control codes and 2-byte custom codes) halves English string byte length (reducing
     staging buffer growth) and allows up to 16 ASCII characters in the 16-byte name slots without moving `0x801b3cb8`.

## Control codes (`^` prefix, jump table `0x801389fc` — all 20 **verified** from disassembly)
Triggered when `byte[cursor*2] == 0x5e ('^')` (`0x80159f04`); dispatched on `byte[cursor*2 + 1] - 0x41` (`0x00..0x36`, `'A'..'w'`).
Unlike Vol. 4, Vol. 5 **adds `^Gxx` and `^Rxx`**, and removes `^s` (maps to no-op `0x8015b670`).

| Code | Byte len | Disasm addr | Effect | Script uses |
|---|---:|---|---|---:|
| `^Axx` | 4 | `0x8015aac8` | Print decimal integer from arg slot `xx` (`0x1048[xx]`) | 0 |
| `^B` / `^b` | 2 | `0x80159fa0` / `0x80159fbc` | Enable / disable alternate brown tint `(0x76, 0x45, 0x00)` (flag bit 12) | 0 / 0 |
| `^Crrggbb` | 8 | `0x8015a4bc` | Set RGB text color (`0x2c..0x2e` = hex `rr`, `gg`, `bb`) | 1,990 |
| `^e` | 2 | `0x8015da34` | End text command immediately | 0 |
| `^Fxx` | 4 | `0x8015a97c` | Switch active font slot (`0x10a3($win) = xx`) | 0 |
| `^Gxx` | 4 | `0x8015aed0` | **NEW in Vol. 5:** insert global string pointer `*(u32*)(0x801b3f98 + dec(xx) * 4)` | 22 |
| `^L` | 2 | `0x8015a92c` | Wait for button press, then clear page | 5,649 |
| `^l` | 2 | `0x8015a870` | Clear page immediately and reset cursor to `(box_x, box_y)` | 166 |
| `^M` | 2 | `0x8015a038` | Wait for button press, then newline | 2,645 |
| `^m` | 2 | `0x80159fdc` | Newline immediately (`cursor_x = box_x`, `cursor_y += 15 + line_sp`) | 19,102 |
| `^Nxx` | 4 | `0x8015b1b0` | Insert character name (decimal `xx`): `00` = `0x801b3cb8` (family, 20 B), `01` = `0x801b3ccc` (given, 20 B), `02` = nickname switch on `*(s16*)0x801a20ac` (`0x80181c7c`/`8c`/`98`/`ac`), `>=03` = `0x801b3ce2 + ((xx-3)/2)*40 + ((xx-3)%2)*20` (Vol. 1–4 protagonist names) | 336 |
| `^O` / `^o` | 2 | `0x80159f64` / `0x80159f80` | Disable / enable auto line-wrap (flag bit 13) | 0 / 0 |
| `^PCnnn` / `^PLnnn` | 6 | `0x8015b430` | Set char spacing (`'C'`, `0x10a0`) or line spacing (else, `0x10a1`) to decimal `nnn` | 14 |
| `^Rxx` | 4 | `0x8015acb8` | **NEW in Vol. 5:** print decimal integer from local VM variable `var[dec(xx) & 0x7f]` (`0x801a2d38`) | 77 |
| `^S` | 2 | `0x8015a944` | Sync / pause-skip flag | 212 |
| `^Txx` | 4 | `0x8015b040` | Insert dynamic string from arg slot `xx` (`0x1048[xx]`) | 0 |
| `^Wxxxx` | 6 | `0x8015a1d0` | Set typing speed (`0x1098`) | 1 |
| `^wxx` | 4 | `0x8015a06c` | Wait `hex(xx)` frames | 474 |

## Font binary format (**verified** via `0x8015d828..0x8015d910` and ASCII bitmap decode of `あ`/`Ａ`/`ａ`/`！`/`♥`)
All 6 font blocks in `DATA00.DAT` share one identical uncompressed format:
- `+0x0000 .. +0x0007`: 8-byte header (`u16 0x0065`, `u8 height = 0x0f`, `u8 0`, `u32 0`).
- `+0x0008 .. +0x746b` (`0x7464` bytes = `7,449` `u32` offsets = `39 × 191`): copied to `0x801b7038 + slot * 0x7760`.
  Index = `lead_idx * 191 + (trail - 0x40)`. Value = byte offset into bitmap pool (`font + 0x75ec`), or `0xffffffff` if absent.
- `+0x746c .. +0x75eb` (`0x180` bytes): copied to `0x801c5ef8` — `64 × u16` custom character codes (`0x746c..0x74eb`)
  followed by `64 × u32` bitmap pool offsets (`0x74ec..0x75eb`).
- `+0x75ec .. EOF`: glyph bitmap pool (base pointer saved at `0x8018a428 + slot * 4`). Each glyph starts with `u16 hdr`:
  - `width = (hdr >> 4) & 0xf` (`1..15` px), `height = hdr & 0xf` (`15` px).
  - `row_bytes = (width + 3) // 4`.
  - Followed by `height * row_bytes` bytes of **2bpp MSB-first** pixel data (`0` = transparent, `1..3` = shade/outline/ink).

### All 6 font files on disc (**patch all 5 live fonts, plus `sec 53491` for cleanliness**)
| `DATA00.DAT` sector | Sectors | Size | Standard SJIS glyphs | Fullwidth alnum | Notes |
|---:|---:|---:|---:|---:|---|
| `3` | 79 | 161,792 B | 2,130 | 62 | Loaded by `sec 1082` (Vol. 2 / story mode) |
| `82` | 70 | 143,360 B | 1,846 | 62 | **Main boot font** (loaded into `0x80010000` by `BOOT`, `sec 1029`/`1040`/`1082`; live-verified) |
| `854` | 119 | 243,712 B | 3,438 | 62 | Full-kanji dialogue font (loaded by `sec 1040` and master hub `sec 32336`) |
| `37906` | 119 | 243,712 B | 3,439 | 62 | Alternate / wider-alnum font (loaded by `sec 1251`, `1584`, `1585`, `1678`, `1688`, ...) |
| `38025` | 24 | 49,152 B | 280 | 62 | Fixed 15px small-charset font (loaded by `sec 40544`, `40564`, `40604`, `77486`) |
| `53491` | 120 | 245,760 B | 3,439 | 62 | Fixed 15px full-kanji font (unreferenced in BFS; unused descriptors in `sec 40638`/`53624`/`53653`) |

## String pointers and staging buffers (**verified** via `0x801594c8`, `0x8015d040`, `0x8015d124`)
Most compiled strings are NUL-terminated and 4-byte aligned (trailing pad-count bytes `0x01..0x03`).
See the phase 4 exceptions below. Phase 1 counted matches by scanning words, which included operands
resembling opcodes and repeated table walks.
1. **`op 0x30 sub 0x0b` direct (`b2 == 0`)** (`0x80159538`): `word[1]` = `u32` byte offset of string within script
   (**10,973 refs** across 1,083 scripts).
2. **`op 0x30 sub 0x0b` indirect (`b2 == 1`)** (`0x80159554`): `word[1]` = `u32` offset to a `u32[]` table of string
   offsets, indexed by `b3` (or local `var[b3 & 0x7f]` if bit 7 is set) (**75,617 refs**). Note: `b2 == 2`/`3` also
   exist at `0x801595a8`/`0x801595fc` (register/byte-offset modes). See below.
3. **`op 0x30 sub 0x17` (`strcat` to staging buffer)** (`0x8015d040`): copies `script_base + word[2]` into
   `script_base + word[1] + var[b2 & 0x7f]` and advances `var[b2 & 0x7f]` by `strlen(src)` (**22,467 refs**).
4. **`op 0x30 sub 0x1d` (`strcat` with `^Nxx` name-length tracking)** (`0x8015d124`): **NEW in Vol. 5** (**4,353 refs**).
   Copies `script_base + word[2]` into `script_base + word[1] + var[b2 & 0x7f]` via `strcpy`, and if `src` starts with
   `"^N"` (`0x8018a298`), adds the resolved runtime name's `strlen` (else `strlen(src)`) to `var[b2 & 0x7f]`.
   - **CRITICAL FOR PHASE 4/5/7:** Both `sub 0x17` and `sub 0x1d` write into pre-allocated space-filled staging buffers
     (`word[1]`) inside the script! The script rebuilder MUST enlarge those staging buffers (or validate max appended
     English byte length) so neither opcode ever overflows into adjacent script data.
   - Note: `op 0x30 sub 0x0c` (`0x801596c0`) is NOT a string pointer (it sets integer `win->0x1038`).

## Phase 4 extraction and coverage (**verified on the original image**)

Run `python -X utf8 tools/extract.py --dump` for missing banks. It preserves existing files.
`python -X utf8 tools/extract.py --check` verifies the dump hash, reads the EXE and archive payloads directly
from Mode 2 LBAs 23 and 190, and compares the source fields of every JSON row. The check verifies pointer
words, non-overlap, the EXE ranges, original byte counts and a separate scan for runs of two or more kana
in every script. Each distinct byte string is decoded and re-encoded through `tools/tbl.py` and compared at
every occurrence. `tbl/jp.tbl` supplements the CP932 double-byte rows with the game's special glyphs.
Commands retain their exact spelling. An original reversed newline (`m^` in sector 40802) is `{reversed_m}`.

The BOOT traversal found 1,082 scripts. The 11 gap scripts add 15 records at 38146, 18 at 38156,
7 at 38260 and 287 at 40584. The other seven contain no text. The 504 script banks and one EXE bank
hold 71,254 records spanning 3,623,106 payload bytes. Of these, 51,944 are translation targets and 19,310
are data. Duplicate text keeps distinct address IDs. A separate scan of the whole archive for the EXE
names with their original padding and NULs found no uncovered copies. Outside scripts, long kana-like
matches included repeated pixel or sample values such as `83 83`. Graphics and movies have their own survey.

| Source | Extraction and constraints |
|---|---|
| `script/sSSSSS.json` | Decimal sector, hexadecimal byte suffix in the ID. JSON offsets are decimal bytes relative to the script. `ptr` lists operand or table locations. `candidates` lists other words equal to the offset, including integer coincidences. Verify their use before changing them. |
| `script/exe.json` | File offsets include the PS-X header. The four half-open intervals are `12fc..138c`, `4a02c..4a0f4`, `4a47c..4a4bc` and `52a9c..52ae0` (hex). Keep 31 names and the separate space at `52aa4` in place. |
| `max` and `box` | Original payload size in **bytes**, excluding terminator and padding. `box` describes source use pending phase 5 measurements. `pool` includes inline choices, name-entry input tables and strings with no ordinary display reference. |
| Mode 1 | The five help pointers at sector 38260 + `318` target `330,46e,556,6c2,7c6` (hex). Preserve zero fill and allow 2-byte alignment. |
| Modes 2 and 3 | Mode 2 adds the resolved byte value or local from word 1 to the script base. 41 display sequences use operands `90` or `8b`. See sector 56425 + `c24`, where `15 01 90 92` reads the table at `1dcc` before display at `c4c`. These and related lists use `lookup`. Two other mode-2 word matches at 42869 and 49010 are data. No mode-3 word was found. |
| Staging | 378 allocations of 5,616 bytes have a `^l` at +800. Split at that and the actual append destinations. Preserve internal offsets until a rebuild can validate or grow the allocation. |
| Fixed fields | Eight 64-byte `card_title` fields follow `53 43 13 01`. Preserve their dynamic name and slot positions. Six arrays of 15 four-byte numbers abut `BISLPS-` identifiers. The 16-byte name at sector 32374 + `ec8` runs straight into a display buffer. |
| `status=data` | 17,186 debug traces and labels, 1,097 staging spans, 918 blanks, 90 fixed slot numbers and 19 binary operands resembling single glyphs. Skip for translation. The direct display at 32315 + `634` (`CATCH釣り`) is a nine-byte menu label, separate from debug traces. |

This is static coverage. Phase 5 still needs to demonstrate each rendering path, distinguish reachable text
from unused copies and check runtime string assembly with markers.

## Phase 1 text source estimates
1. **`DATA00.DAT` scripts** (457 of 1,082 BFS scripts contain JP text):
   - **30,580 unique JP strings** (`795,256` unique JP bytes) referenced via `op 0x30 sub 0x0b` (direct + indirect),
     `sub 0x17`, and `sub 0x1d`.
   - Includes all main Gochachiru story episodes, crossover scenarios (Vol. 1 *DKG*, Vol. 2 *Shisha*, Vol. 3 *Rubbish
     Blazon*, Vol. 4 *Catch!*), Memory Card Load/Save (`sec 31712`), Data Convert, Shops, Name Entry, Minigames, Manga
     Cafe, and Omake.
   - Phase 4 also covered all four gap scripts with JP and leftover developer strings.
2. **`SLPS_029.44` (Main EXE)** (**verified** via `jp_left.py --sjis --kanji-runs --min 2` + manual hex audit):
   - **Only 3 real Japanese string clusters exist in the entire EXE** (all other `jp_left.py` hits, including
     `0x801897a0` and `0x80189db0`, are verified MIPS code or 16-bit SPU pitch/step tables):
     1. **`.rodata` (`0x80138afc..0x80138b8b`, file `0x012fc..0x0138b`):** 4 nicknames (`ベロゲンチョ`, `ゲリドラス`,
        `ウンチョザエモン`, `ボンボリアン`) + 5 default names (`みょうじ　　　　`, `なまえ　　　　　`, `トンプソン`, `カタルーシ`,
        `アルフレッド`).
     2. **Boot script data pool (`0x8018182c..0x801818f0`, file `0x4a02c..0x4a0f0`):** 10 space-padded 16-byte (+ NUL +
        3-byte `0x03` pad = 20-byte stride) default names: `みょうじ`, `なまえ`, `トンプソン`, `ダイク`, `秋山`, `圭介`,
        `カタルーシ`, `アルフレッド`, `里見`, `英彦`.
     3. **`.data` (`0x80181c7c..0x80181cbb`, file `0x4a47c..0x4a4bb`):** 4 `^N02` nicknames (`ベロゲンチョ`, `ゲリドラス`,
        `ウンチョザエモン`, `ボンボリアン`) **and `.sdata` (`0x8018a29c..0x8018a2df`, file `0x52a9c..0x52adf`):** 8 short
        default names used by `op 0x30 sub 0x1d` (`チル`, `ダイク`, `秋山`, `圭介`, `里見`, `英彦`, `プリル`, `アル`).

## Phase 2 debug-tool leads
- **Master mode & scene warp:** `BOOT` (`0x8017fde4`) launches `sec 78970` (51 top-level mode/menu/town/event scripts)
  and `sec 32336` (250 scenario scripts). A PCSX-Redux Lua hook on `0x8013cd10` (swapping the loaded `DataRef` `sec`/`cnt`
  in `$a1` when `sec 78974` or `sec 78970` loads) or patching the mode/scene selector variable in `0x801a2d38` gives
  instant cold-boot warps to every chapter, menu, minigame, and ending.
- **String viewer:** hooking `op 0x30 sub 0x0b` (`0x80159538`) / `0x80159ef4` lets one cold boot per script block
  display every string through the game's real text box.
- **Leftover debug menu:** `sec 32270` (`デバッグジャンプだよん`) exists on disc (note: its own `DataRef` table has 6 stale
  offsets, so prefer our own `warp.lua` over relying on `sec 32270`).
