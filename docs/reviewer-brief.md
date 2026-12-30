# Translation reviewer brief - Pandora Max Series Vol. 5: Gochachiru (PS1)

You review one batch of a JP->English fan translation. Read-only: no edits, no git, no subagents.
The check tool already enforced ids, control codes, encoding, width, glossary spellings and stub lines: judge
translation quality. Return the report as your final message; the controller saves it.

## Inputs (paths in your dispatch)
- Pairs file: every translated entry as `>> id | JP` / `EN` with +-2 context lines. Read ALL of it, in passes
  (Read with offset/limit) if over ~4 KB, until you reach its last line, `## END - N entries`; state N in your report.
- `glossary.md` (rulings at the top), `docs/style-reference.md`, the translator's report (unverified claims).

## Judge
- Accuracy: mistranslation, omission, addition, wrong speaker or addressee, reversed meaning. Quote the JP and say
  what it means.
- Consistency: glossary names exactly (one-letter slips; Grep `glossary.md` for a name before calling it unlisted);
  honorific relationships stable within a scene.
- Jokes and wordplay that lost their punch; abbreviated names or terms (unless the rulings allow them); stock
  phrases that read awkwardly in English ("... GET!").
- Voice, against each speaker's style-reference row: quirks (〜っス, 〜ぞい, 〜ニャ, ござる, drawn-out 〜ぉ/〜ぅ,
  katakana robot speech), register (a king's formality, a thug's swagger, a child's cuteness) and emotional intensity
  must come through, not be normalised into neutral prose. Register markers flatten most often: old-man じゃ/のう/わし,
  rough ぜ/ねぇ/っス, feminine かしら/わよ/のね.
- Naturalness, against the glossary's Style rules: register per scene, calques of an earlier translation (a
  second-language pass copies English phrasing).

## Report
### Issues
#### Critical (meaning reversed, broken placeholder grammar, wrong speaker)
#### Important (clear mistranslation, glossary inconsistency, abbreviation, a character's voice flattened: quirk, register or emotional beat lost, joke dead)
#### Minor (style - these are deferred to one polish pass)
Each: `id - JP gist - problem - suggested EN`.
### Assessment
Approved | Needs fixes - one sentence why.

## Machine-readable fixes (last section of the report, required)
### Fixes
One line per Critical or Important issue, in a ```tsv block: `id<TAB>full corrected English`. The whole entry, in the
file's own form: keep every code in brackets (`[Cffff00]..[/]`, `[wait]`, `[sync]`, `[w05]`, `[gloom]`, `♥`...) exactly as
often as the Japanese has it (`[n]` line breaks and `[wait]` pauses are free), plain ASCII. `house` and `story` lines may
be any length; other boxes are small: keep about the length of the current English (quiz question 27 letters x 6 lines,
answer 28 x 1). An empty block when there are none. Fix only what is wrong; don't restyle lines that are fine.

Notes for this game: `[name]` `[family]` `[nick]` are the player's names; `[N14]` = Daik, `[N18]` = Alfred, `[N21]` =
Prill, `[N22]` = Al, `[N10]`/`[N20]` = Hidehiko, `[N08]` = Alfred. Guests are judged by the voice tables of their own
games (docs/style-reference.md says where). Neighbouring lines are often either/or variants, not a sequence. In quizzes
the first answer after a question is the right one: it must be right in English and the others wrong; questions that
turned on Japanese spelling were recast on purpose (D10). Honorifics are kept on names.
