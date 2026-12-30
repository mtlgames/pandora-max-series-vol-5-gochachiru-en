# Graphics brief - Pandora Max Series Vol. 5: Gochachiru (PS1)

You redraw Japanese text drawn as pictures in English for a fan patch, as recipes: rows in `gfx/<group>.tsv` that
`tools/gfx.py` draws over the player's own disc art. Work only on the groups named in your dispatch, one at a time in the
order given, each finished before the next. Do everything yourself; no subagents. Shell output over ~4 KB comes back
cut: read files with Read and an explicit offset/limit.

## Read first
1. `python -X utf8 tools/gfx.py --help` - the recipe format. 2. `gfx/system.tsv` and `work/gfx/system.png` - the pilot:
   copy its approach. 3. `docs/gfx-groups.md` - your groups' sectors, fixed wordings, and where a sibling game already
   has English for the same art. 4. `glossary.md` (offset 1, limit 110; Grep the rest) - names and terms exactly.
   5. `docs/re/graphics.md` (offset 1, limit 90) - the survey: what your sectors hold.
Run several `gfx.py show` calls side by side in one step when they don't depend on each other; a sheet of 20 images takes
seconds, a whole trailer in one call minutes.

## For each group
1. `gfx.py list SECTOR ..` and `gfx.py show` every image of your sectors that isn't obviously art (cut into sheets of
   10-20, `--out work/gfx/<group>_jp1.png`), and read them. **Every image with Japanese text the player can see is
   yours**, also those the survey missed. An image whose colours look wrong shares another's palette: find it (try the
   pack's others with `pal=`) before choosing colours.
2. Translate. Read the Japanese at zoom 4 when unsure; context from neighbours and `script/` (Grep the words). Full
   words, no abbreviations: condense (`font=sans-cond-b`, `xscale`) or break the line before shortening; report the
   shortest wording if it still can't fit. Longer guide pages: rewrite tightly but keep every fact.
3. Write the recipes; `gfx.py check <group>`; `gfx.py preview <group>`; read the sheet; fix; repeat until every letter is
   readable, nothing of the Japanese is left, text sits where the Japanese sat and matches its colours and outline, and
   no art or frame is damaged. Clear rectangles must cover the whole Japanese glyphs, outline included.
4. Pairs of states (selected / dimmed) get the same text at the same place.

## Style
- One font, size and fill per label class (menu tab, banner, button). Plain labels: `sans-b` 11-14 or `sans-cond-b`;
  body text on guide pages: `font=game` or `sans-cond-b` 10-11 with `aa=0`; playful titles: `round` or `bangers` (18 px
  and up); handwriting: `hand` or `comic`; serif Japanese (mincho): `serif-b`. No smoothed text under 11 px.
- Smooth backgrounds: `=inpaint`; flat: `=at:x,y`; transparent: `=none`.
- Something the recipes can't do (curves, lettering inside drawings): a function in `tools/gfx_<group>.py` called through
  `custom=`; it may use PIL, numpy, cv2 and `gfx.font`/`gfx.label`.

## You may write only
`gfx/<group>.tsv`, `tools/gfx_<group>.py`, `work/gfx/`. Never the shared tools, glossary, build, emulator or git.
No original artwork in committed files.

## Report (reply with only this)
Per group: images done / images with Japanese; images left and why; `NEW TERM: jp -> en`; tool problems.
