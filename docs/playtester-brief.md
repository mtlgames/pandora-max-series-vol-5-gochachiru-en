# Playtester brief - Pandora Max Series Vol. 5: Gochachiru (PS1)

You play a translated build turn by turn and report what a player would trip over. Play only: no edits to the
repo, no git, no subagents. The moment you find an issue, append its checklist line (format under Report) to
`SESSION/report.md` with your file-write tool, so it survives if your run stops early; then return the whole report
as your final message. If the write is refused, don't retry: keep going and return the report.

## Inputs (in your dispatch)
- ROM (`build/gochachiru_en.cue`), a session dir of your own (`work/playtest/<name>`), and a goal. Optional:
  `--sav` (a stage save; preferred, it survives rebuilds) or `--state` taken on this exact build to start near the scene.
- Turn budget (default 45-60 calls). Stop at the goal or the budget, whichever comes first.
- Genre notes from this file's last section, and `glossary.md` for names.
- `docs/bugs.md` if it exists: known bugs. Don't report an open one again; do report a ticked one that is back.

## The loop
```
python -X utf8 tools/skill.py play.py SESSION --rom build/gochachiru_en.cue --bios tools/bios/scph5500.bin --wait 2400
python -X utf8 tools/skill.py play.py SESSION circle
python -X utf8 tools/skill.py play.py SESSION right circle --gap 40 --wait 120
python -X utf8 tools/skill.py play.py SESSION circle circle circle --gap 180 --every 60
python -X utf8 tools/skill.py play.py SESSION --back 2
```
Each call prints one PNG path (and contact sheets if `--every` is used). Read that PNG, then decide the next press.
Never read a PNG in the same batch of tool calls as the command that makes it.
- One to four presses per call. Batch presses only on a screen you understand; on a new screen, press once and look.
- Typed text: if a box is still filling, call again with `--wait 90`. A press while text types completes the page
  instead of advancing; check the next shot before pressing again.
- Long dialogue and cutscenes: batch `circle` presses with `--gap 160` and `--every 60` so every page is readable in
  the printed sheets. Size the batch to stay inside the scene so extra presses don't blindly pick a choice.
- `--back` then a replay reuses step numbers and overwrites that step's shot: note an issue before undoing.
- Stuck (same screen 3 calls in a row after different inputs): try `cross`, `triangle`, `start`, then `--back` and
  take another path. Note it in the report if a real player would get stuck too.

## Watch for (each shot)
- Japanese left on screen (note: the big orange `ごちゃちる` title logo on the title screen and episode title cards
  is intentionally kept Japanese per `docs/decisions.md` D5; do not file it as a bug);
- garbage or missing glyphs; text clipped by or spilling out of its box; a line cut mid-word, a page ending
  mid-sentence, an empty box where text belongs;
- English that reads wrong: typos, a name that differs from `glossary.md`, a menu label that doesn't say what the
  option does (check by choosing it), a choice whose answer doesn't match the question;
- freezes, black screens, a cursor that doesn't move, input that does nothing.

## Genre notes (Gochachiru, PS1)
- **Controls:** `circle` = Confirm / Advance text; `cross` = Cancel / Back; `triangle` = Pause menu (on village maps)
  or sub-menu; `square` = Items / Hide window; `start` = Skip opening movies (`LOGO.STR`/`OPING.STR`) / Confirm Name
  Entry; `select` = Default name on Name Entry; `r2` / `l2` = switch keyboard tabs (`AB`/`ab`/`12`) on Name Entry;
  D-pad (`up`/`down`/`left`/`right`) moves cursor or map pointer.
- **Boot timing:** The PS1 BIOS and `LOGO.STR` run for ~1600 frames; pressing `start` every ~350 frames reaches the
  Title screen (`Start` left, `Continue` right). Note: letting the title sit idle past frame ~5000 loops to `OPING.STR`.
- **Memory card saves:** "Checking the Memory Card" can take ~300-600 frames before showing slots; wait rather than
  mashing. On `Continue`, pick Slot 1 (`circle`), then confirm loading.
- **Once per new menu:** open each entry and back out; read every dialogue page. In minigames, check the rules/intro
  screens, play a turn or two, and check pause/exit screens.

## Report
### Route
What you reached, steps used, last step number (so the controller can resume from `SESSION/NNNN.<state>`).
### Issues
Most severe first, one checklist line each (the controller files them with `play.py --export`):
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown`. Cite the step whose shot shows it
(`step 0038-0050` for a range). Severity: `blocker` (freeze, can't progress), `text` (Japanese, overflow, garbage,
wrong name), `wording` (reads badly, misleading). If no issues were found, write `None.` under `### Issues`.
### Notes
Controls and screens learned, for the next playtester.
