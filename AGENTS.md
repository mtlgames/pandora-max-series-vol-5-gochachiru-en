# Pandora Max Series Vol. 5: Gochachiru (PS1) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: the SKILL.md in the folder `python tools/skill.py` prints). `python -X utf8 tools/skill.py <script.py> ...` runs a skill script. Read its SKILL.md before ROM, text or QA work; never paste a `plugins/cache/<hash>` path.

## Commands (run from repo root)
- Hooks:    `git config core.hooksPath tools/hooks` (once per clone)
- Tools:    `python -X utf8 tools/skill.py fetch_emu.py pcsx` (also `psx-bios`, `mkpsxiso`, `armips`, `xdelta3`; `--version` pins)
- Build:    `python -X utf8 tools/build.py` -> `build/gochachiru_en.bin` + `.cue` (checks the dump against `rom.sha1` first; `--identity` = no patches, must equal the dump)
- Markers:  `python -X utf8 tools/marker_gate.py` builds `build/marker.cue`, runs the cold-boot tour and width probes, and checks `docs/boxes.tsv`. See `docs/re/marker.md`.
- Check:    `python -X utf8 tools/check.py`  (tests + lint; the pre-commit hook runs this)
- Smoke:    `python -X utf8 tools/skill.py emu.py build/gochachiru_en.cue --out work/qa/smoke --frames 3200 --smoke` (title menu; the original is black until ~frame 1000, and again when the title times out near 5000)
- States:   `python -X utf8 tools/skill.py scene_states.py regen tools/debug/scenes.tsv --rom build/gochachiru_en.cue --warp tools/debug/warp.lua --out work/states --jobs 4 --resume` (53 cold-boot warps; no `--debugger`)
- Saves:    `python -X utf8 tools/debug/save.py make-cases` (captures `work/saves/base.mcd` and builds boot-checked `case_*.mcd` fixtures; layout in `tools/debug/save_layout.md`)
- Viewer:   `python -X utf8 tools/debug/view_strings.py --rom build/gochachiru_en.cue --out work/qa/viewer_check --sec 72939 --start 0 --limit 8` (renders any strings in the game's `op 0x30` box)
- Release:  `python -X utf8 tools/release.py --version X.Y` (phase 9 adds it; never publish without the user)

## Paths
- Original disc: `rom/Pandora Max Series Vol. 5 - Gochachiru (Japan).bin/.cue` (SLPS-02944; gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). Unpacked, never edited: `work/disc/tree/` + `layout.xml` (`tools/build.py` makes it).
- Emulator: this repo's own PCSX-Redux QA fork qa-3 in `tools/pcsx/`, BIOS `tools/bios/scph5500.bin`; mkpsxiso 2.30, armips 0.11.0, xdelta3 3.1.0 beside it (gitignored; URLs in each `SOURCE.txt`).
- Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/`. Tables: `tbl/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- Emulator runs can queue for a machine-wide slot shared with other projects: run them in the background; don't raise `EMU_SLOTS`. Never pipe `emu.py` (the guard blocks it): redirect to a file and read the exit code.
- Sibling projects, same series: `../pandora-max-series-vol-{1,2,3,4}-*` (read their `docs/re/`; never edit them from here).

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
