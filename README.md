# Pandora Max Series Vol. 5: Gochachiru English translation

Unofficial English fan translation of **Pandora Max Series Vol. 5: Gochachiru** (PlayStation, Japan, Pandora Box,
2000, SLPS-02944): the source text, redrawn graphics, movie patches, assembly hooks, and tools that build the patch.

This repository holds no game data or pre-patched disc images; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a memory
card save (`.mcd`) or savestate helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue & story (Gocha Village episodes, Vol. 1–4 Crossover scenarios, bonus guests, quizzes) | Translated (100% — 34,545 distinct entries / 44,835 reachable script slots verified, 0 leftover Japanese) |
| Menus, village maps, shops, items, minigames, save/load, Data Convert, Omake | Translated (100%) with custom proportional VWF English font & pre-wrapped layout |
| Name entry | Translated — Latin keyboard (`AB` uppercase, `ab` lowercase, `12` digits & symbols), up to 8 letters per name |
| Graphics with text (menus, maps, episode cards, minigames, signs, SFX, cards, gallery, reader postcards, trailers) | Translated (1,182 redrawn TIMs / 1,032 unique pictures); original Japanese `ごちゃちる` title logo kept (D5) |
| Movies (`OPING.STR`, `CHIRU.STR`, `DKG.STR`, `ONI.STR`, `ENDING.STR`) | Translated via block-level MDEC redraws (`LOGO.STR` is already English): opening sign, *Chiru-chan Drawing Song* lyrics, *Dragon Knights Glorious* & *ONI Zero* trailers, and ending staff roll |
| Ending staff roll & credits | Translated (100% in `ENDING.STR`) |

Progress and verification details: [docs/status.md](docs/status.md).

## Supported base disc (Redump)

Match your dump against [Redump (`SLPS-02944`)](http://redump.org/discs/quicksearch/SLPS-02944/) before patching:

| File | Size (bytes) | CRC32 | MD5 | SHA-1 |
|---|---:|---|---|---|
| `Pandora Max Series Vol. 5 - Gochachiru (Japan).bin` | `392,273,616` | `DABA0895` | `7a0c0afcb29846f78dde13426c57111f` | `04f3bbfaa0ea844ae39485bfe29817b69ebaecab` |
| `Pandora Max Series Vol. 5 - Gochachiru (Japan).cue` | `112` | `51C38485` | `029cfe1e5baa586b72b86364f00ccfd1` | `3466128457d61487a90a8b4cc812eba61cf71f1b` |

## Applying a release patch

1. Patch your `.bin` with [Delta Patcher](https://github.com/marco-calautti/DeltaPatcher) or `xdelta3`:
   ```sh
   xdelta3 -d -s "Pandora Max Series Vol. 5 - Gochachiru (Japan).bin" Gochachiru_EN_v1.0.xdelta gochachiru_en.bin
   ```
2. Place a matching `gochachiru_en.cue` beside `gochachiru_en.bin`:
   ```
   FILE "gochachiru_en.bin" BINARY
     TRACK 01 MODE2/2352
       INDEX 01 00:00:00
   ```
3. **Always cold-boot the patched disc.** Do not load savestates taken on the Japanese disc (savestates carry old code,
   pointers, and VRAM). In-game memory card saves are compatible, though names saved on a Japanese card stay as saved.

Tested in **PCSX-Redux** (QA fork) with the Japanese `SCPH-5500` BIOS across a 67-scene cold-boot visual QA tour
(298 contact sheets reviewed), full 24,754-page text-renderer coverage verification (32,677/32,677 strings shown),
stress-save menu tests, and 4 multi-chapter agent playtests.

## Known issues

- **Japanese title logo:** the big orange `ごちゃちる` title logo on the title screen, opening movie, and episode title
  cards remains Japanese (no official English logo; D5).
- **Promo trailers (`ONI.STR`, `DKG.STR`):** in the *ONI Zero* trailer, the decorative vertical brush calligraphy stays
  visible over the moving artwork while full English subtitles appear in the black bars and still captions are redrawn;
  brief/sliding captured Japanese gameplay screens inside the *ONI Zero* and *Dragon Knights Glorious* trailers remain
  as captured (D13).
- **Reader postcards & pub wall:** reader fan-art postcards (`s61672`–`s61903`) and the pub wall (`65376_00`) are
  redrawn in English, with illegible low-resolution handwriting filled in by sense from the readable portions and staff
  captions (D16).
- **Console memory card save titles:** PlayStation memory card titles allow 20 Shift-JIS cells after the player's name
  and slot number, so two crossover titles are abbreviated there only (`DK VS Rubbish Blazon`, `Catch! Kimochi Sens.`;
  D14).
- **Unreachable data:** 13 unreferenced inline pool string copies (nothing in the game points to them) and relocated
  original Japanese name bytes in `SLPS_029.44` (0 live code references) remain unused in place.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `gfx/` | Redrawn graphics tables and source recipes. |
| `tbl/` | Character tables, TIM inventory, and kept-graphics audit list. |
| `tools/asm/` | MIPS assembly hooks (`names.asm` for 8-letter English default names, nicknames, and renderer fixes). |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, graphics, movies, lint, QA tour, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |

## Build your own patched disc

Needs Python 3.12+ with `pytest`, `Pillow`, and `numpy`, Windows x64 for `mkpsxiso` and `armips` as wired here, and
your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/pandora-max-series-vol-5-gochachiru-en.git
cd pandora-max-series-vol-5-gochachiru-en
git config core.hooksPath tools/hooks
# mkpsxiso 2.30 (https://github.com/Lameguy64/mkpsxiso/releases/tag/v2.30) goes in tools/mkpsxiso/mkpsxiso-2.30-win64/
# armips 0.11.0 goes in tools/armips/armips.exe
# copy your verified dump (.bin + .cue) to rom/ (the build refuses any other dump, see rom.sha1)
python -X utf8 tools/build.py    # -> build/gochachiru_en.bin + .cue
python -X utf8 tools/check.py    # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Credits & licence

Tools and English translation: MIT. The original Japanese text in `script/` belongs to the game's rights holders and is
included only so the translation can be checked against it. Font licences are documented in [docs/fonts.md](docs/fonts.md).
This project is unofficial and not affiliated with Pandora Box. Do not share pre-patched discs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
