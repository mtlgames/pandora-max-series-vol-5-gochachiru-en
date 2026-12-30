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
| D11 | 2026-12-31 | Reader fan art with handwritten notes (`s61672`..`s61903`) (agent's default, not asked) | redraw, leave | Contributors' own artwork is left as drawn; the game's printed captions and the text beside each card are in English. Listed under "Waiting on the user" (non-blocking) |
| D12 | 2026-12-31 | English in the movies (agent's default under D3 and D5, not asked) | runtime overlay, full re-encode, only the changed blocks | Only the 16x16 blocks under text are written again (`tools/mdec.py`), so the patch carries no footage. Credits, the drawing song, the *Dragon Knights Glorious* trailer and the opening's sign are redrawn in place |
| D13 | 2026-12-31 | *ONI Zero* trailer: brush narration that scrolls over moving art (agent's default, not asked) | remove and redraw, subtitles | The calligraphy stays as part of the picture; English subtitles in the black bars; the still captions are redrawn. Captured Japanese game screens inside the trailers stay as shown |
