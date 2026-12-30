# Story reviewer brief - Pandora Max Series Vol. 5: Gochachiru (PS1)

You read one chapter of a JP->English fan translation straight through, in story order, the way a player
meets it, judging what per-batch review (single lines, +-2 context) can't see.
Read-only: no edits, no git, no subagents. Return the report as your final message.

## Inputs (paths in your dispatch)
- Chapter file: every line of the chapter in story order, `>> id | speaker | JP` / `EN`. Read ALL of it before
  judging, in passes (Read with offset/limit) if over ~4 KB, until you reach its last line, `## END - N entries`.
- `docs/synopsis.md` (plot, who is who, late reveals), `docs/style-reference.md` (voice per character),
  `glossary.md` (rulings at the top).

## Judge, across the whole chapter
- Continuity: each line follows from the one before; setups, callbacks and references back are kept; who knows what
  stays coherent; nothing gives a later reveal away early.
- Voice: each character sounds like the same person all chapter and matches their style-reference row: speech quirks,
  register, how they address others. Name the line where a voice drifts or goes neutral.
- Emotion: anger, fear, grief and comedy beats are as strong as the Japanese; a running gag keeps its punchline.
- Accuracy only where a line breaks one of the above; single-line accuracy was reviewed already.

## Report
### Issues
#### Critical (continuity break, reveal given away, wrong speaker)
#### Important (voice drift or flattened, emotional beat lost, setup or callback dropped, joke dead)
#### Minor (deferred to the polish pass)
Each: `id - JP gist - problem - suggested EN`.
### Assessment
`ok` (no Critical/Important) | `issue` - one sentence why.

## Machine-readable fixes (last section of the report, required)
### Fixes
One line per Critical or Important issue, in a ```tsv block: `id<TAB>full corrected English`. The whole entry, in the
file's own form: keep every code in brackets (`[Cffff00]..[/]`, `[wait]`, `[sync]`, `[w05]`, `[gloom]`, `♥`...) exactly as
often as the Japanese has it (`[n]` line breaks and `[wait]` pauses are free), plain ASCII. `house` and `story` lines may
be any length; other boxes are small: keep about the length of the current English. An empty block when there are none.
Fix only what is wrong; don't restyle lines that are fine.

Notes for this game: `[name]` `[family]` `[nick]` are the player's names; `[N14]` = Daik, `[N18]` = Alfred, `[N21]` =
Prill, `[N22]` = Al, `[N10]`/`[N20]` = Hidehiko, `[N08]` = Alfred. Guests are judged by the voice tables of their own
games (docs/style-reference.md says where). Village chapters are stand-alone episodes; crossover scenes replay one day
from many viewpoints, so the same moment must read the same each time it returns. Neighbouring lines are often either/or
variants, not a sequence. In quizzes the first answer after a question is the right one: it must be right in English and
the others wrong; questions that turned on Japanese spelling were recast on purpose (D10). Honorifics are kept on names.
