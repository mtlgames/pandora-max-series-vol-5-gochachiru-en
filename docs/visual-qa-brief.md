# Visual-QA reviewer brief - Pandora Max Series Vol. 5: Gochachiru (PS1)

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- Optional: the original disc's sheets (same ids) and `glossary.md`.

## How to look
- Read each sheet whole first. If you can't read a line letter by letter, zoom:
  `python -X utf8 tools/skill.py sheet.py SHEET.png --crop x,y,w,h --zoom 3 --out <scratch>/<your chunk>/crop.png`.
  Keep every file you write in your chunk's own folder. Still unreadable: `issue` "unreadable at sheet scale".
- When something looks wrong, look at the Japanese frames of the same script. If the original shows the same thing, it
  is the game's own behaviour: `ok`, with a note.
- Zoom into every Yes/No prompt, selection box, menu row and speech bubble: a few pixels of misalignment don't show at
  sheet scale.

## Judge
An `issue` is any of:
- Japanese still visible;
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its selection box, a label, a bubble;
- garbage tiles, wrong or missing glyphs, stray pixels across letters, old lettering left beside or under English;
- broken line breaks: a word split mid-line, a one-word last line that reads badly;
- an empty box where text belongs, or a scene that is black or stuck where the Japanese one plays on;
- a cursor or icon covering a letter; two choices joined on one line; a page whose first row is blank; text left over
  from the previous screen;
- a name that differs from `glossary.md`.

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Systematic", "minor" or "nit"
is never a reason for `ok`.

Standing non-bugs, `ok`:
- text still typing out, a box mid-fade or mid-scroll, a cursor caught mid-blink, a scene still loading;
- anything identical in the original's frames;
- each run boots straight into one script with the same button presses, so the English and Japanese frames show different
  lines at the same frame number, the player's name can be blank, a character can be missing, and a minigame can be lost;
- a script started this way can sit on a black or empty screen on both discs;
- `cover/*` sheets are 2× zoomed text-box crops from the in-game string viewer (hosted in Chiru's House): judge the
  rendered text, glyphs, spacing, truncation and line breaks, not the host background behind it (the host room's sprite
  outlines can cross letter edges when non-dialogue boxes render higher up, and runtime placeholders such as player or
  item names can be blank in the standalone viewer). In `cover/cover_house_*`,
  row 0 is intentionally blank when a line has no speaker nameplate (nameplates are drawn separately on row 0 by `nameplate`
  units). In `cover/cover_key-help_*`, the Name Entry `{L1}{R1}` button icons are absent from the Chiru's House host font
  (the raw icon bytes display as `r)r)` and a blank gap; the real Name Entry screen with its own icons is verified in
  `scenes/name_entry`);
- the big orange `ごちゃちる` logo on the title screen and episode title cards stays Japanese per `docs/decisions.md` D5;
  episode title cards animate from 5 fixed-width sprite tiles placed at fixed screen offsets (and `s31731` picks a random
  episode per run; its black upper-frame scene fade at f006000–f006400 is a normal transition before dialogue resumes at
  f006506);
- in `scenes/trailer_rubbish`, the engine stamps a single dot tile three times at fixed intervals (`. . .`), matching the
  Japanese `・・・` ellipses;
- in `sweep/*`, pressing `down` during Chiru-episode narration triggers the game's own "reread" restart on both discs;
- deliberate trick-answer misspellings in the quiz (e.g., `Wimbledoh` for JP `ウィンブルドソ`) match the original;
- `0x819e` (`◇` in Shift-JIS) is the original game font's comic sweat-drop icon (used in dialogue and in the quiz trick
  choice `Miracle◇Harp-chan`), not a broken star;
- in `cover/cover_house_*`, the small green icon occasionally peeking at the bottom edge of the crop is the game's
  animated Keroppa page-wait prompt sprite;
- in `scenes/name_entry`, the blue cursor rectangle around the first grid cell (`A`) sits at the exact same pixel
  coordinates as on the original Japanese disc (`JP name_entry f001820`);
- letters are the game's own 16-pixel variable-width style, drawn close together;
- the brush narration in the *ONI Zero* trailer stays Japanese with English subtitles in the black bars, and the
  brief/sliding captured Japanese game screens inside the *ONI Zero* and *Dragon Knights Glorious* trailers stay as shown
  (`docs/decisions.md` D13);
- company names, logos and `©` lines the original already prints in English.

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which frame, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.
