# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release (ready to start). The latest verified image is `build/gochachiru_en.bin` (SHA-1
  `95d63501d8f6957c36828137cd175dbf08cbae3b`; every line, image and movie in English).
- **Done:**
  - phase 0: repo wired (hooks, `rom.sha1`, build, check), tools fetched, emulator selfcheck passes, guard hook blocks
    canary, identity build passes (`tests/test_identity.py`).
  - phase 1: full research & recon verified and documented in `docs/re/` (`disc.md`, `archives.md`, `text.md`,
    `graphics.md`). Verified no earlier English patch/tools, no compression, `DATA00.DAT` sector-addressed `DataRef`
    engine (3,499 BFS blocks / 98.55% of 79,063 sectors; all 52 gaps and 8 stale `sec 32270` debug-menu overlaps
    explained), native proportional 2bpp VWF text engine (`op 0x30`, 20 `^` control codes incl. Vol. 5's `^Gxx`/`^Rxx`
    and `sub 0x1d` `^Nxx`-tracking `strcat`, 6 font files, 30,580 unique JP strings across 457 scripts + 3 EXE name
    clusters), live-verified in PCSX-Redux (`work/recon/emu_verify/log.txt`), and 100% graphics survey across all
    1,005 `VRAM` packs (4,752 non-empty unique TIMs) + all 6 `.STR` movies.
  - phase 2: full debug tool (`tools/debug/`), no `--debugger` required.
    - `tools/debug/warp.lua` + `tools/debug/scenes.tsv`: 53 cold-boot warps covering title, pause/options/item menus,
      all 3 save/load UIs, Data Convert, Name Entry, Location Warp, Game Over, Credits (`ENDING.STR`), all 4 district
      maps, story/shops/village hubs, all 10 minigames, all 4 Vol. 1–4 crossover scenarios & bonus launchers, Sound
      Test, Card Book, Gallery, Info Corner, and promo trailers. All 53/53 pass `scene_states.py regen` with proof shots
      and savestates in `work/states/`.
    - `tools/debug/save.py` + `tools/debug/save_layout.md` + `tests/test_save.py`: captures real game-written base save
      `work/saves/base.mcd` (`BISLPS-02945CHIRU_00`, 1,031-word 32-bit payload checksum at `block+0x200` + MC frame
      XORs), edits fields (`G[0..127]`, `F[0..19]`, flags, names, options), and generates 4 boot-checked fixtures
      (`case_village.mcd`, `case_downtown.mcd`, `case_residential.mcd`, `case_custom_name.mcd`); 4/4 pass
      `scene_states.py --sav-cases` with `--sav-flag 0x801a2038=0x32`.
    - `tools/debug/string_viewer.lua` + `tools/debug/view_strings.py`: renders any script strings through the real
      `op 0x30` dialogue box (`HOST='chiru'` wood-branch box or `HOST='dkg'` full-kanji font `sec 854`), logs `TEXT <id>`
      for `textcover.py`, and builds 2× zoomed contact sheets (`work/qa/viewer_check/sheet.png`, 8/8 verified).
  - Phase 3 passed `python -X utf8 tools/build.py --identity`. A separate fresh unpack and repack matched
    both the dump and `build/identity.bin` byte for byte across all 392,273,616 bytes
    (SHA-1 `04f3bbfaa0ea844ae39485bfe29817b69ebaecab`). The 3,200-frame cold-boot smoke test on
    `build/identity.cue` passed in PCSX-Redux (`work/qa/identity-smoke/`).
  - Phase 4 passed `python -X utf8 tools/extract.py --check` against the SHA-1 checked original. The 505
    JSON banks cover 71,254 records (3,623,106 bytes) from 1,093 scanned scripts and the EXE. There are
    51,944 translation targets and 19,310 data rows. See `docs/re/text.md` for pointer and slot semantics.
  - Phase 5 passed `python -X utf8 tools/marker_gate.py` with zero box errors. The marker BIN has SHA-1
    `e2df9c462b432527a1d3f2f31aae4a6f7b07793c`. The original two-byte VWF now draws the project's
    Latin glyphs in all six font banks. The title smoke, 53 cold boots, 12 extra routes, game-written card
    and 69 viewer probes passed. See `docs/re/marker.md` for IDs, exclusions, staging and scope.
  - Phase 6 passed its check: 34,545 entries with no lint problem, 108 of 108 batches and 35 of 35 story chapters
    reviewed (12 of them the quiz; the crossover's 11 run in the order the game plays them, `tools/routes_story.py`) with
    no Critical or Important note open. Notes not followed, with the reason: `docs/review-rulings.tsv`. 1,182 images are
    redrawn (`docs/gfx-groups.md`), the readers' postcards and the pub wall among them (D16: some handwriting is guessed),
    and five movies (`tools/movies.py`). The other 3,821 pictures were each looked at (`tbl/gfx_left.tsv`; `gfx.py check`
    fails on one in neither list): art, the logo, or marks too small to read. Still Japanese: the logo, the brush
    narration of the *ONI Zero* trailer beside its English subtitles, and the brief/sliding captured Japanese game
    screens inside the *ONI Zero* and *Dragon Knights Glorious* trailers (D13).
  - Phase 7 passed its check. `tools/verify.py` unpacks the built disc and compares it with the dump (the disc's own
    `romdiff.py`): only the fonts, the listed images, script sectors, names and five movies differ, and every English
    line is read back through its pointers.
  - Phase 8 passed its check on `build/gochachiru_en.bin` (SHA-1 `95d63501d8f6957c36828137cd175dbf08cbae3b`):
    - Cold-boot smoke passed (`work/qa/smoke`, exit 0, final frame has content).
    - Full string coverage via `tools/cover.py run`: 32,677/32,677 strings shown in `textcover.py` (0 waived, 0 failing)
      and 24,759/24,759 rendered pages checked with 0 bad (`tools/cover.py check`); `boxes.py` 0 problems.
    - Full visual QA gate (`work/qa/manifest.tsv` + `work/qa/verdicts`, reviewed by `claude:claude-sonnet-5-6` via
      `vqa.py` / `review_agent.py`): 298/298 sheets (61 2× zoomed `cover` sheets, 67 `scenes` sheets including all 5
      movies and graphics-text groups, 8 `stress` sheets across 4 stress saves `work/saves/stress_*.mcd`, and 162
      EN-over-JP `sweep` sheets) have current `ok`/`fixed` verdicts on build `95d63501`, 0 stale, 0 issues, 0 unticked
      polish lines, and 0 waivers.
    - Choice and centred menu boxes pass `tools/qa_tour.py inkbox` (9/9 OK within `--tol 2`: `saveload_dkg` Yes/No,
      `saveload_catch` Yes/No, `saveload` Yes/No & title, `options` title, `minigame_launcher`, `scenario_hub`, and
      village choice box).
    - Fixed visual QA and engine findings during Phase 8: `op 0x30/0x0b` lookup sign-extension (`lh` -> `lhu`),
      `op 0x30/0x1d` speaker-name clamp, `s77327` inline-GOTO pool pointers and quiz-card line counts, long narration
      `[page]` splits (guarding the ~512-glyph table limit in `tests/test_gates.py`), episode title card layout and
      centering (`gfx/titles.tsv`), `minigame_launcher` `Awachiru`/`Sushi Snatch` VRAM edge bleed and centering
      (`gfx/launch.tsv`), `saveload_dkg` Yes/No centering (`gfx/saves.tsv`), trailer/UI graphics, and movie fade frames.
- **Next:** phase 9: add `tools/release.py`, capture the 4 project-page screenshots (`docs/screenshots/`), run agent
  playtesters on the release candidate across chapters, verify `jp_left.py` and `patchaudit.py`, and build the verified
  release zip (do NOT run `gh release create`).
- **Open bugs:** none.
- **Not verified:** Some layout probes replay geometry in the shared viewer. Check translated text against native
  art and actual variable lengths in the later tour. Pool reachability and growth beyond the original script
  slots are not proven. Keyboard input in the PCSX-Redux window (unattended run; the test needs the desktop's focus; scripted
  input works); the dump's hash against Redump (hashes in `docs/re/disc.md`; `LOGO.STR` is dated 2018).
- **Waiting on the user:** nothing holds up the work. When convenient: open `tools/pcsx/pcsx-redux.exe`, load the disc and
  check the keyboard moves the menus; compare the dump's hashes with Redump. Two calls made without you, change them if you
  disagree: the postcards' unreadable handwriting is filled in by sense (D16 lists the cards), and the trailers keep
  the *ONI Zero* brush strokes under English subtitles and the brief/sliding captured Japanese game screens in *ONI Zero*
  and *Dragon Knights Glorious* as shown (D13).
