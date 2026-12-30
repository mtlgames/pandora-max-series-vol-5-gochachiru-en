# Translator brief - Pandora Max Series Vol. 5: Gochachiru (PS1, 2000)

You translate part of the Japanese script into English for a fan patch. It is a deadpan nonsense comedy about the girl
Chiru and her animal village, with minigames, shops, a 3,000-question quiz and crossover stories with the casts of
Vol. 1-4 of the series.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the
next. Do all translation yourself: no subagents, no machine-translation scripts. Read files over ~4 KB with Read and an
explicit offset/limit: shell output and whole-file reads come back cut.

## Read first
1. `docs/style-reference.md` - voices and approved pairs. For guests from Vol. 1-4, also the voice table it points to.
2. `build/terms_<batch>.txt` - binding glossary rows for this batch (all of them: `glossary.md`).
3. Batches with form `story`/`speaker`/`narration`: `docs/synopsis.md` - who is who, what each scene (the `sNNNNN` of an
   id) is about, reveals. Read the two "Premise" and two "Who is who" sections once (offset/limit), then grep your scene
   ids. One day is replayed from about twenty viewpoints: before a scene marked `alt sXXXXX`, grep that scene's lines in
   `work/tl/*.out.tsv` (`grep -h sXXXXX`) and reuse the English of every line that is the same or nearly the same.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>form<TAB>limit<TAB>Japanese`, in script order; use neighbours for context. Text that repeats
elsewhere appears once, so a scene may skip a line. Neighbouring lines are often either/or variants of one moment (the
player's sex, a choice, first or second visit), and several lines in a row can be one sentence cut around a branch: make
every combination read well.
- form: `house` (village dialogue), `story` (crossover dialogue), `narration`, `help`; `choice`, `lower-choice`,
  `story-choice` (one option a line: keep the number of lines); `question` then its four answers (**the first answer is
  the right one**); item, card, shop, dish and fish names; `*-detail` notes on them; others by name.
- limit: `41x3` = about 41 letters a line, 3 lines. The tool wraps lines itself. `house` and `story` text of any length
  turns by itself (it scrolls, waiting for a button); every other form must fit its lines.

## Codes
- `[n]` is a line break of the Japanese layout. **Leave it out** and write flowing English; keep it only where a break
  means something (options, lists, headings).
- `[wait]` waits for a button, then the text scrolls on. Put it at the matching pause; drop or add as the English needs.
- `[family]` `[name]` `[nick]`: the player's family name, given name and silly nickname. `[N04]`/`[N14]` = Daik,
  `[N03]`/`[N13]` Thompson, `[N06]`/`[N16]` Keisuke, `[N05]`/`[N15]` Akiyama, `[N08]`/`[N18]` = Alfred,
  `[N07]`/`[N17]` Catalusi, `[N10]`/`[N20]` = Hidehiko, `[N09]`/`[N19]` Satomi, `[N21]` = Prill, `[N22]` = Al (short for
  Alfred). Keep the code, never type the name; no a/an before one, no glued suffix except an honorific.
- `[R50]`, `[G13]`: a number or word the game fills in; `[R50]0` is that number with a zero behind it. Copy it.
- Copy every other code, same number, at the matching word: `[Cff00ff]drums[/]` colours a word, `[w10]` is a pause of so
  many frames, `[sync]` waits for the picture, `{L1}` is a button icon. `{space_icon}` may be dropped.
- Keep the symbols ♥ ♪ ☆ ★ ○ × □ △ ■ ◇ ▽ ； ｜ where they are drawn icons, buttons or comic marks; as many ♥ as the
  Japanese.
- Plain ASCII otherwise: straight quotes, `...`, `--`, `~`, half-width digits. No quotation marks round spoken lines
  unless the Japanese has 「」.

## Output: `work/tl/<batch>.out.tsv`, written with your Write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. Write a batch in one go; then fix lines with Edit.

## Validate
`python -X utf8 tools/batches.py check <batch>` from the repo root until it prints OK. One line:
`python -X utf8 tools/batches.py fit "text" --id ID`. Don't edit anything in `tools/`, `script/`, `glossary.md`, `docs/`.
Glossary errors: reword so the term appears; if the Japanese word truly isn't the term here, report it as FALSE HIT and
leave that line as it should read.

## Style
- Faithful: keep the information and order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Jokes and
  puns must land in English (no notes).
- Keep the speaker audible (style-reference). A line any speaker could have said is a mistake.
- Quiz: the right answer must be right and the three wrong ones wrong **in English**, plausible and of the same kind.
  If a question turns on Japanese spelling, readings or wordplay, recast it on the same subject so it works for an
  English reader, keep the right answer first, and report it as `RECAST: id`. Use real English names for people, places,
  films, foods and laws. Don't fix facts that have changed since 2000.
- Item, dish and fish names: the usual English name, Title Case; gag items keep the gag. If two different items would
  get the same English, tell them apart.
- Honorifics stay on names (Butch-san). Name order Western. No abbreviations of names or terms: a line that can't fit
  without losing meaning keeps the meaning and is reported LONG.

## Report (reply with only this)
Batches done and entry counts; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`,
`RECAST: id`, `FALSE HIT: term - note`.
