# Pandora Max Series Vol. 5: Gochachiru English translation

Unofficial English fan translation of **Pandora Max Series Vol. 5: Gochachiru** (PlayStation, Japan, 2000, SLPS-02944):
the source text and tools that build the patch.

**Work in progress: there is no patch to play yet.** This repository holds no game data you can play; you need your own
dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue / story | Not started |
| Menus, system messages | Not started |
| Graphics with text, movie subtitles | Not started |

Progress: [docs/status.md](docs/status.md).

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched disc

Needs Python 3.12+ with `pytest`, Windows x64 for mkpsxiso as wired here, and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/pandora-max-series-vol-5-gochachiru-en.git
cd pandora-max-series-vol-5-gochachiru-en
git config core.hooksPath tools/hooks
# mkpsxiso 2.30 (https://github.com/Lameguy64/mkpsxiso/releases/tag/v2.30) goes in tools/mkpsxiso/mkpsxiso-2.30-win64/
# copy your dump to rom/ as:
#   Pandora Max Series Vol. 5 - Gochachiru (Japan).bin  (392273616 bytes)
#     SHA-1 04f3bbfaa0ea844ae39485bfe29817b69ebaecab
#   Pandora Max Series Vol. 5 - Gochachiru (Japan).cue
#   (the build refuses any other dump, see rom.sha1)
python -X utf8 tools/build.py    # -> build/gochachiru_en.bin + .cue
python -X utf8 tools/check.py    # tests
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` belongs to the game's rights holders and is
included only so the translation can be checked against it. This project is not affiliated with them.
Do not share patched discs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
