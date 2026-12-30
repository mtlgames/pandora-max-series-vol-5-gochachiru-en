# Archives, compression, and script VM (`DATA00.DAT`)

All findings below are **verified** by disassembling `SLPS_029.44` (`0x8013cd10`, `0x8013cdf4`, `0x80140cd8`, `0x80147e24`,
`0x80147ebc`, `0x801551c0`, `0x8015d6a0`), recursively walking all 79,063 sectors of `DATA00.DAT`, and confirming live
sector loads in PCSX-Redux (`work/recon/emu_verify/log.txt`).

## Compression: none
- **verified** (disassembly of all 5 `DATA00.DAT` load call sites + `0x801551c0`, full parse of all 1,005 `VRAM` packs /
  6,477 TIMs, 6 fonts, and 1,082 scripts): neither `SLPS_029.44` nor `DATA00.DAT` uses LZ or custom compression.
  - Scripts, fonts, `VRAM`/`.TIM` packs, `.VAB`, `.SEQ`, and animation assets are stored uncompressed on 2048-byte
    sector boundaries.
  - Only the six `.STR` movies use standard PS1 MDEC video + XA ADPCM audio compression.

## `DATA00.DAT` addressing (no central directory)
`DATA00.DAT` (`161,921,024` bytes = `79,063` × 2048-byte sectors) has **no master directory header**. Every disc read
into `DATA00.DAT` goes through `0x801551c0`, called only by two thin wrappers in the EXE:
- `0x8013cd10(archive_id, loc, dev_name)` — allocates `byte_size` from heap (`0x80148508`) and reads raw sectors.
  Only 3 callers: `op 0x09` sub-ops 1 (`0x80140e2c`), 2 (`0x80140fc0`), and 4 (`0x801412c0`).
- `0x8013cdf4(dst, archive_id, loc, dev_name)` — reads raw sectors into a caller-supplied buffer.
  Only 2 callers: `op 0x09` sub-op 3 (`0x8014118c`) and `op 0x30 sub 0xff` (`0x8015d7b0`, font loader into `0x80010000`).

Each file reference is an 8-byte descriptor inside the caller script's data pool:
```c
struct DataRef {
    uint32_t archive_id; // 0 = DATA00.DAT (entry 0 of 0x801819ac); -1 = dev PC-host stub (unused on retail)
    uint32_t loc;        // bits 31..24 = sector_count (1..255); bits 23..0 = start_sector in DATA00.DAT
};
```
- `byte_size = (loc >> 24) << 11` (maximum 255 sectors = `522,240` bytes per load).
- `start_sector = loc & 0x00ffffff` (24-bit sector offset from start of `DATA00.DAT`).
- **Implication for builds:** growing any script, font, or `VRAM` pack past its original sector count is clean — repack
  `DATA00.DAT` sequentially (or append resized blocks) and update every `DataRef` (both `start_sector` and
  `sector_count`), keeping each block ≤ 255 sectors.

## Script VM architecture (**verified** via `0x80147e24..0x80147f80`)
- The VM executes a linked list of active script tasks (`head = *(u32*)0x8018a2e4`, `cur = *(u32*)0x8018a324`). Each task
  struct has:
  - `+0x00` (`u16`): task flags (bit 5 `0x20` = paused/yield)
  - `+0x02` (`u8`): local variable bank id (indexes 16-bit local variable table at `0x801a2d38`, stride `128` bytes = 64 vars/bank)
  - `+0x5c` (`u32`): PC in **32-bit words** (starts at `1`, i.e. byte offset `4`, immediately after the `u32 byte_size` header)
  - `+0x60` (`u32`): RAM pointer to loaded script base
  - `+0x64` (`u32`): pointer to text window object (used by `op 0x30`)
  - `+0x68` (`u32`): parent task pointer; `+0x70` (`u32`): next task pointer
- Word 0 of every script file is `u32 byte_size` (`<= sector_count * 2048`).
- At `0x80147f38`, each instruction word's low byte (`b0`) indexes the VM opcode table at `0x801819c4` (`0x00..0x2a`,
  `0x2f` = `0x80156e14`, `0x30` = `0x80158fd8` text/font engine, `0x31` = `0x8015e3f4`).
- Byte 1 (`b1`) is the sub-opcode; byte 2 (`b2`) is the addressing mode (`0` = direct `u32` offset in script; `!= 0` =
  indirect `u32[]` offset table indexed by `word[1]` low byte, or `var[b & 0x7f]` if bit 7 `0x80` is set).
- **File-loading opcodes (all 5 verified):**
  - `op 0x09 sub 1` (`0x80140d48`): load child script into script slot table `0x801a1d40`
  - `op 0x09 sub 2` (`0x80140edc`): load `VRAM` / binary asset into asset slot table `0x801a1fd8`
  - `op 0x09 sub 3` (`0x80141070`): load data directly into script-local buffer at `word[3]`
  - `op 0x09 sub 4` (`0x801411dc`): load audio (`VAB`/`SEQ`/`.VB`) into audio slot table `0x801b5578`
  - `op 0x30 sub 0xff` (`0x8015d6a0`): load font file into fixed RAM buffer `0x80010000` (slot `b3`)

## Complete `DATA00.DAT` block inventory (**verified** via BFS from boot script `0x8017fde4`)
Walking `op 0x09` and `op 0x30 sub 0xff` recursively from the EXE's boot script (`0x8017fde4`, 7,020 B) discovers
**3,499 blocks** covering **77,915 / 79,063 sectors (98.55%)**:

| Category | Blocks | Sectors | Size | Magic / notes |
|---|---:|---:|---:|---|
| `SCRIPT` | 1,082 | 24,719 | 48.28 MB | Word 0 = `u32 byte_size` (457 contain JP text; see `docs/re/text.md`) |
| `VRAM` | 975 | 29,521 | 57.66 MB | Magic `VRAM` + `u32 offsets[]` (`0xffffffff`-terminated) + PS1 `.TIM`s |
| `ASSET_OTHER` | 619 | 21,084 | 41.18 MB | `.VB` waveform bodies, animation/sprite data (no text) |
| `VAB` | 597 | 1,546 | 3.02 MB | Magic `pBAV` (PS1 VAB soundbank headers) |
| `SEQ` | 221 | 786 | 1.54 MB | Magic `pQES` (PS1 SEQ music) |
| `FONT` | 5 | 411 | 0.80 MB | Header `65 00 0f 00` (`sec 3, 82, 854, 37906, 38025`; 6th font `sec 53491` is unreferenced) |

### Overlaps and uncovered gap sectors (1,148 sectors = 1.45%, 52 gaps — all verified)
- **Zero live overlaps:** the only 8 overlapping `DataRef`s found in BFS all come from one leftover developer debug menu
  script, **`sec 32270`** (`デバッグジャンプだよん`, `+0x0c8c..+0x0cb4`), whose stale sector offsets (`56273, 56289, 56303,
  57512, 57557, 57608`) point into the middle of newer `VRAM` packs.
- **Uncovered gaps (52 gaps, 1,148 sectors):**
  - 24 × 1-sector unreferenced `pQES` audio files (`sec 30653..31639`, descriptors sitting unused in `sec 79041`).
  - 17 unreferenced `VRAM` packs (`sec 32399..37785`, e.g. 5 alternate swirl frames `37497..37785` sitting unreferenced
    between live frames in `sec 40624`; unpacked and surveyed alongside the 975 live packs).
  - 1 unreferenced 6th font file (`sec 53491`, 120 sectors; descriptors sit unused in `sec 40638`/`53624`/`53653`).
  - 11 scripts outside the load graph, four with Japanese records (phase 4 checked all eleven):
    - `sec 38146` (10 sec) + `sec 38156` (8 sec): Data Convert memory-card selection scripts (unreferenced descriptors in
      `sec 74706` and Manga Cafe scripts `38183..38256`). No matching script load was found from BOOT.
    - `sec 38260` (2 sec): `■マンガ喫茶について` help text (unreferenced descriptor in `sec 74706`).
    - `sec 40584` (20 sec): name-list/test script (`チル`, `みょうじ`, `なまえ`, `ベロゲンチョ`; zero `DataRef`s anywhere in
      `DATA00.DAT`).
    - `sec 670, 40540, 52979, 53893, 53930, 60351, 76147`: zero JP text.

## Top-level script hierarchy (**verified** from boot script `0x8017fde4` + live emulator log)
The embedded boot script (`0x8017fde4`) loads global font `sec 82`, global UI `VRAM` packs (`sec 79056`, `79006`,
`79039`), and core system scripts:
- **`sec 78974`** (32 sec): Title Screen controller (`VRAM sec 63925` + `63996`, verified live).
- **`sec 78970`** (2 sec): **Master Mode / Hub Controller** — directly dispatches **51 child scripts**, including:
  - Main intro / opening (`sec 31667`), Memory Card Load/Save (`sec 31712`, `VRAM sec 37821`, verified live),
  - Town / Village hubs & episodes (`sec 31726..32322`, `sec 973..1157`, `sec 2885..2933`),
  - **`sec 32336`** (12 sec): **Master Scenario / Episode Hub** — references **250 child scripts** (plus sub-hubs
    `sec 74717` [49 scripts], `sec 1040` [43 scripts], `sec 1082` [35 scripts], `sec 31906` [77 scripts], `sec 31863`
    [46 scripts], `sec 32046` [45 scripts]),
  - Leftover dev debug menu (`sec 32270`: `デバッグジャンプだよん`).
- **`sec 78972`** (2 sec), **`sec 3793`** (1 sec), **`sec 79040`** (1 sec): global helpers.
- **`sec 0`** (3 sec): Global BG / VRAM loader (168 `VRAM` packs).
- **`sec 79041`** (15 sec): Global BGM / SE audio loader (591 `VAB`, 591 `.VB`, 221 `SEQ`).
- **`sec 707`** (67 sec): Secondary mode hub (7 child scripts `sec 39535..39608`, 12 `VRAM` packs).

## `VRAM` TIM container format (**verified** across all 1,005 `VRAM` packs / 6,477 TIMs)
```
0x00            char[4]   "VRAM"
0x04            u32[]     Byte offsets to each TIM relative to "VRAM", terminated by 0xFFFFFFFF
offsets[i]..    TIM       Standard PS1 .TIM image (magic 0x00000010; 5,168 4bpp + 1,309 8bpp = 6,477 TIMs)
```
- **Zero standalone bare TIMs:** all 11 sector-aligned `0x00000010` headers in `DATA00.DAT` lie inside `VRAM` packs.
- **Shared CLUTs:** 3,734 of 6,477 TIMs have `has_clut == 0` and inherit a CLUT uploaded by an earlier TIM in the same
  `VRAM` pack. Always preserve palette indices and verify every highlight/alternate state in-game.
- **Deduplication:** 6,477 total TIMs reduce to **4,753 unique** (4,752 non-empty). Many UI/card TIMs appear in multiple
  `VRAM` packs (`x2..x21`); Phase 6/7 redraws MUST patch every identical copy by content hash.
