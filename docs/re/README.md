# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| [disc.md](disc.md) | prior work, disc files, STR movies, EXE header, RAM memory map, free space | verified (disassembly, STR parse, live boot) |
| [archives.md](archives.md) | compression (none), `DATA00.DAT` `DataRef` format, script VM, BFS inventory, `VRAM` TIM format | verified (disassembly, BFS, live load hook) |
| [text.md](text.md) | `op 0x30` VWF renderer, SJIS & custom encoding, 20 `^` control codes, 6 fonts, string pointers/staging buffers, EXE & script text inventory | verified (disassembly, bitmap decode, live draw hook) |
| [marker.md](marker.md) | English encoding, compact marker reference, screen budgets, staging and checks | cold boots and op 30 stress tests |
| [graphics.md](graphics.md) | 100% survey of all 1,005 `VRAM` packs (4,752 unique TIMs) and all 6 `.STR` movies | verified (79 contact sheets + 6 STR frame sheets) |
