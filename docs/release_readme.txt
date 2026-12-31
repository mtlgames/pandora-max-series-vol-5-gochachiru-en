Pandora Max Series Vol. 5: Gochachiru — English Fan Translation v{VERSION}
==========================================================================

Unofficial English fan translation for PlayStation (SLPS-02944, Japan).
No game files or pre-patched disc images are distributed. You must supply
your own dump of the original Japanese disc.

Translation status
------------------
- Dialogue & story (Gocha Village episodes, Vol. 1-4 Crossover scenarios,
  bonus guests, quizzes): Translated (100% — 34,545 distinct entries /
  44,835 reachable script slots verified, 0 leftover Japanese)
- Menus, village maps, shops, items, minigames, save/load, Data Convert,
  Omake: Translated (100%) with custom proportional VWF English font and
  pre-wrapped layout
- Name entry: Full Latin keyboard (AB uppercase, ab lowercase, 12 digits
  and symbols), up to 8 letters per name
- Graphics with text (menus, maps, episode cards, minigames, signs, SFX,
  cards, gallery, reader postcards, trailers): Translated (1,182 redrawn
  TIMs / 1,032 unique pictures); original Japanese title logo kept
- Movies (OPING.STR, CHIRU.STR, DKG.STR, ONI.STR, ENDING.STR): Translated
  via block-level MDEC redraws (LOGO.STR is already English) — opening
  sign, Chiru-chan Drawing Song lyrics, Dragon Knights Glorious and ONI
  Zero trailers, and ending staff roll
- Ending staff roll & credits: Translated (100%)

Supported base disc (Redump, SLPS-02944)
----------------------------------------
Pandora Max Series Vol. 5 - Gochachiru (Japan).bin
  {BASE}
Pandora Max Series Vol. 5 - Gochachiru (Japan).cue
  112 bytes, CRC32 51C38485, SHA-1 3466128457d61487a90a8b4cc812eba61cf71f1b

Expected patched output
-----------------------
  {PATCHED}

How to apply the patch
----------------------
1. Use Delta Patcher (https://github.com/marco-calautti/DeltaPatcher) or
   xdelta3 on the command line:
     xdelta3 -d -s "Pandora Max Series Vol. 5 - Gochachiru (Japan).bin" Gochachiru_EN_v{VERSION}.xdelta gochachiru_en.bin
2. Create a matching gochachiru_en.cue file beside gochachiru_en.bin:
     FILE "gochachiru_en.bin" BINARY
       TRACK 01 MODE2/2352
         INDEX 01 00:00:00
3. Boot the patched .cue from a cold boot. Do NOT load old Japanese
   savestates (savestates retain old code, pointers, and VRAM). In-game
   memory card saves are compatible, though names saved on a Japanese card
   stay as saved.

Testing & compatibility
-----------------------
- Verified via headless cold-boot QA tour (67 scenes, 298 contact sheets),
  full 24,754-page text renderer verification (32,677/32,677 strings shown),
  stress-save menu checks, and 4 multi-chapter playtests in PCSX-Redux
  (QA fork) with SCPH-5500 BIOS.
- Controls (Japanese PS1 layout): Circle = Confirm / Advance text,
  Cross = Cancel / Back, Triangle = Pause / Sub-menu, Square = Items /
  Hide UI, Start = Skip movies / Confirm Name Entry, Select = Default Name,
  L2/R2 = Switch keyboard tabs on Name Entry.

Known issues & notes
--------------------
- Japanese title logo: the big orange Japanese title logo on the title
  screen, opening movie, and episode title cards remains Japanese (no
  official English logo).
- Promo trailers (ONI.STR, DKG.STR): in the ONI Zero trailer, decorative
  vertical brush calligraphy stays visible over moving artwork beside
  English subtitles in the black bars while still captions are redrawn;
  brief/sliding captured Japanese gameplay screens in the ONI Zero and
  Dragon Knights Glorious trailers remain as captured.
- Reader postcards & pub wall: reader fan-art postcards and the pub wall
  are redrawn in English, with illegible low-resolution handwriting filled
  in by sense from readable portions and staff captions.
- Console memory card save titles: because PlayStation card headers leave
  20 cells after the player name and slot number, two crossover titles are
  abbreviated there only ("DK VS Rubbish Blazon", "Catch! Kimochi Sens.").
- Unreachable data: 13 unreferenced inline pool string copies and
  relocated original Japanese name bytes in SLPS_029.44 (0 live code
  references) remain unused in place.

Credits & licence
-----------------
- Tools and English translation: MIT licence (source repository:
  https://github.com/mtlgames/pandora-max-series-vol-5-gochachiru-en).
- Fonts: original hand-drawn 2bpp Latin font (MIT), plus Liberation Sans/
  Serif/Narrow, Anton, Bangers, Comic Neue, Lilita One, and Patrick Hand
  for redrawn graphics (see docs/fonts.md in the repository for full font
  licences).
- This translation was made with extensive AI assistance (Claude by
  Anthropic). Bug reports and wording corrections are welcome on GitHub.
- Pandora Max Series Vol. 5: Gochachiru is (c) Pandora Box. This project
  is unofficial and not affiliated with the rights holders. Do not share
  pre-patched discs.
