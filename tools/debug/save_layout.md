# Save file & PS1 Memory Card layout (`SLPS-02944`)

All offsets and formulas below are **verified** by disassembling `SLPS_029.44` (`op 0x2f` save/load at
`0x80156e14..0x80157840`, serializers `0x801472bc`/`0x80147358` and `0x80164004`/`0x80164040`), and confirmed against
the real game-written Memory Card fixture `work/saves/base.mcd` (`BISLPS-02945CHIRU_00`, captured via `save.py capture-base`).

## PS1 Memory Card container (`.mcd`, 131,072 bytes = 16 × 8,192-byte blocks)
- **Block 0 (`0x0000..0x1FFF`)**:
  - Frame 0 (`0x0000..0x007F`): `"MC"` magic, zero padding, byte `0x7F` = XOR of bytes `0x00..0x7E`.
  - Frames 1..15 (`0x0080..0x07FF`, 128 bytes each): directory entries for slots 1..15.
    - `+0x00` (`u32`): `0x00000051` (in-use single-block file) or `0x000000A0` (free)
    - `+0x04` (`u32`): file size (`0x00002000` = 8,192 bytes = 1 block)
    - `+0x08` (`u16`): next block (`0xFFFF` = end)
    - `+0x0A` (20 B): filename (`BISLPS-02945CHIRU_00`..`BISLPS-02945CHIRU_14`, NUL-padded; shared with Standard Edition `SLPS-02945`)
    - `+0x7F` (`u8`): XOR checksum of bytes `+0x00..+0x7E`.
- **Save Block `slot` (`slot * 0x2000`, 8,192 bytes)**:
  - `+0x000 .. +0x07F` (128 B): PS1 Save Header (`"SC"`, icon flag, block count `0x01`, 64-byte Shift-JIS title at
    `+0x04..+0x43`, 16-color icon CLUT at `+0x60..+0x7F`).
  - `+0x080 .. +0x1FF` (384 B): 3-frame 16×16 4bpp PS1 save icon.
  - **`+0x200 .. +0x203` (4 B): `u32` payload checksum** (`0x80157454` / `0x801574c4`):
    - Unsigned 32-bit sum of all `0x407` (`1,031`) little-endian `u32` words from `+0x204` through `+0x121F` (`sum & 0xFFFFFFFF`).
  - **`+0x204 .. +0x121F` (`0x101C` = 4,124 bytes): serialized game state payload** (5 contiguous RAM regions).
  - `+0x1220 .. +0x1FFF`: unused padding (`0xFF` or `0x00`).

## Serialized payload map (`block + 0x204 .. block + 0x121F`)

| Block offset | Payload offset | Size | PS1 RAM address | Contents |
|---:|---:|---:|---:|---|
| `0x204..0x303` | `0x000..0x0FF` | `0x100` (256 B) | `0x801a2038..0x801a2137` | 128 × `int16` global variables `G[0..127]` (`op 0x0c` sub `3..5`). `G[2]` (`blk+0x208`, RAM `0x801a203c`) = money (default `1000`). `G[0x69]` (`blk+0x2D6`, RAM `0x801a210a`) = current district map (`0`=Gocha Village `sec 31726`, `1`=Downtown `sec 31656`, `2`=Residential `sec 31651`, `3`=Butchi's Job `sec 31640`). `G[0x6a..0x79]` = per-map cursor/return coordinates. |
| `0x304..0x353` | `0x100..0x14F` | `0x50` (80 B) | `0x801b3e88..0x801b3ed7` | 20 × `u32` global bitmasks `F[0..19]` (`op 0x0c` sub `0..2`). |
| `0x354..0x453` | `0x150..0x24F` | `0x100` (256 B) | `0x801a1eb8..0x801a1fb7` | 256 B global story/event bitflags. |
| `0x454..0x1053` | `0x250..0xE4F` | `0xC00` (3,072 B) | `0x801a2138..0x801a2d37` | Extended global arrays (inventory/item counts, character cards, scores, episode flags). |
| `0x1054..0x121F` | `0xE50..0x101B` | `0x1CC` (460 B) | `0x801b3cb8..0x801b3e83` | System & profile block (`op 0x31`): see breakdown below. |

### System & profile block (`block + 0x1054`, RAM `0x801b3cb8`)

| Block offset | Rel | Size | PS1 RAM | Field |
|---:|---:|---:|---:|---|
| `0x1054` | `+0x000` | 20 B | `0x801b3cb8` | Protagonist family name (up to 16 B Shift-JIS + NUL + pad; default `みょうじ　　　　`) |
| `0x1068` | `+0x014` | 20 B | `0x801b3ccc` | Protagonist given name (up to 16 B Shift-JIS + NUL + pad; default `なまえ　　　　　`) |
| `0x107C` | `+0x028` | `u8` | `0x801b3ce0` | `op 0x31` slot 6 (gender / profile byte) |
| `0x107D` | `+0x029` | `u8` | `0x801b3ce1` | `op 0x31` slot 7 |
| `0x107E` | `+0x02A` | 400 B | `0x801b3ce2` | Imported / default Vol. 1–4 protagonist name pairs (`^N03..`, 20 B stride) |
| `0x120E` | `+0x1BA` | `u16` | `0x801b3e72` | BGM volume (`0..0x7F`, default `0x7F`) |
| `0x1210` | `+0x1BC` | `u16` | `0x801b3e74` | SE volume (`0..0x7F`, default `0x7F`) |
| `0x1212` | `+0x1BE` | `u16` | `0x801b3e76` | Message speed (`0`=Slow, `1`=Normal, `2`=Fast, `0xFFFF`=Instant) |
| `0x1214` | `+0x1C0` | `u16` | `0x801b3e78` | `op 0x31` slot 8 |
| `0x1216` | `+0x1C2` | `u16` | `0x801b3e7a` | `op 0x31` slot 9 |
| `0x1218` | `+0x1C4` | `u16` | `0x801b3e7c` | `op 0x31` slot 10 |
| `0x121C` | `+0x1C8` | `u32` | `0x801b3e80` | Options bitflags (bit 0 = Sound/Stereo, bit 1 = Vibration, bit 2 = Choice Color) |
