# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D3 and D5-D8 are the owner's standing answers, given in the run prompt before work started.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-31 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first) |
| D2 | 2026-12-31 | Romanization source for names | official, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons |
| D3 | 2026-12-31 | Credits | stay Japanese, translate | English |
| D4 | 2026-12-31 | Abbreviations | engine work first (default), abbreviate | Skill default, not asked: engine work first; abbreviate only as a flagged last resort |
| D5 | 2026-12-31 | Graphics text left in Japanese | none (default), list | None: translate titles, menus, banners and cards. The original Japanese logo stays only if there is no official English version |
| D6 | 2026-12-31 | Specs and plans | need approval, pre-approved | Pre-approved; keep going through checkpoints. Never `gh release create`, never change the repo's visibility |
| D7 | 2026-12-31 | Review agent | claude, codex, opencode, antigravity | codex, through the skill's `review_agent.py` |
| D8 | 2026-12-31 | Existing saves | use the user's, none | None provided; build the debug tool |
| D9 | 2026-12-31 | Spelling where the Vol. 1-4 translations disagree (agent's default, not asked; change it in `glossary.md`) | one volume's list, or each guest's home game | A guest is spelled as in the game they come from (Daik, Porche, Glicken from Vol. 1; Phorkyas, Stein, Ifuree from Vol. 3). Village: "Chiru", not "Chill": this disc's own files say `CHIRU.STR` and `CHIRU_00` (D2). Title "Gochachiru" |
| D10 | 2026-12-31 | Quiz questions that turn on Japanese spelling or readings (agent's default, not asked) | literal, recast | Recast on the same subject so an English reader can answer; first answer stays the right one; facts stay as of 2000 |
| D11 | 2026-12-31 | Reader fan art with handwritten notes (`s61672`..`s61903`) (agent's default, not asked) | redraw, leave | Superseded by D16. First left as drawn; D5 names no exception but the logo, so the notes are now redrawn |
| D12 | 2026-12-31 | English in the movies (agent's default under D3 and D5, not asked) | runtime overlay, full re-encode, only the changed blocks | Only the 16x16 blocks under text are written again (`tools/mdec.py`), so the patch carries no footage. Credits, the drawing song, the *Dragon Knights Glorious* trailer and the opening's sign are redrawn in place |
| D13 | 2026-12-31 | *ONI Zero* trailer: brush narration that scrolls over moving art, and captured game screens in the trailers (agent's default, not asked) | remove and redraw, subtitles / leave captures | The calligraphy stays as part of the picture; English subtitles in the black bars; the still captions are redrawn. Every line of narration is translated; the Japanese strokes stay visible beside the English. Captured Japanese game screens inside the *ONI Zero* (frames ~1560–1595 and ~1655–1695, briefly cross-fading behind the brush narration) and *Dragon Knights Glorious* (sliding/split-screen footage) trailers stay as shown. The owner has not ruled on this: see "Waiting on the user" |
| D14 | 2027-01-01 | Save titles in the console's memory card screen (agent's default under D4, not asked) | drop a game's name, abbreviate | The console gives a title 32 two-byte cells and 12 of them hold the player's name and the slot number, so 20 are left: "DK VS Rubbish Blazon", "Catch! Kimochi Sens.". Abbreviated there only |
| D15 | 2027-01-01 | Review agent (the harness's setting; replaces D7) | codex, claude | `claude:claude-sonnet-5-6`, through the skill's `review_agent.py` |
| D16 | 2027-01-01 | Reader postcards (`s61672`..`s61903`) and the pub wall (`65376_00`) (agent's default under D5, not asked) | redraw, leave | Redrawn in English (`gfx/posts1.tsv`, `gfx/posts2.tsv`). The scans are about 120 x 176 pixels, so part of the handwriting can't be read. Unread parts give the sense of the words that can be read and of the printed caption, not a line-by-line translation: most of 61837, 61738 and the note on 61727; the PS on 61694 and 61760; the small note on 61771 and the regret in its long one; the body of 61848; small text on 61793; "My darling" on 61815; the seal "SHO" on 61826. The pub's cut-off strips got pub wording that fits the visible letters |
