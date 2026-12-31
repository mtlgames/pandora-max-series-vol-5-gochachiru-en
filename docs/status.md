# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release (complete — v1.0 built and verified; not published). The final release image is
  `build/gochachiru_en.bin` (`419,836,704` bytes, CRC32 `BFA3F96E`, SHA-1 `dd18f2b03f4342e24acc6334172dac6093aec06d`),
  packaged locally at `release/Gochachiru_EN_v1.0.zip` (SHA-1 `402056ab09f17516c44ec214c93a17a1d5f38ca8`;
  `Gochachiru_EN_v1.0.xdelta` SHA-1 `4d67b7e2ae2ef2e72fa303790cd6cc932501629b` + `README.txt`).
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
  - Phase 9 passed `python -X utf8 tools/release.py --version 1.0 --force` on `build/gochachiru_en.bin` (SHA-1
    `dd18f2b03f4342e24acc6334172dac6093aec06d`):
    - Added `tools/release.py`, `tools/release_checks.py`, `docs/jp_known.txt`, `docs/playtester-brief.md`,
      `docs/release_readme.txt`, `docs/bugs.md`, updated `README.md` and `docs/fonts.md`, and committed 4 full-frame
      page screenshots in `docs/screenshots/` (`01-title.png`, `02-dialogue.png`, `03-play.png`, `04-menu.png`).
    - Ran 4 multi-chapter agent playtests (`pt_opening`, `pt_village`, `pt_districts`, `pt_crossover`) on the release
      candidate, exported all 9 report lines to `docs/bugs.md`, and resolved every item (7 fixed and re-verified
      in-game: `52303_13` DKG intro left-clip `"Human, why do you fight us?"`, `38049_04`/`38049_18` Name Entry help
      labels & prompt, `insert.ellipses()` converting all 113 skipped ellipsis-only `todo` lines including
      `s41255_0326c`, and dream wake-up ellipses; 2 `case_downtown.mcd` fixture observations verified identical on the
      original Japanese disc in `work/qa/repro_downtown_jp2/f005840.png`).
    - Refreshed story-pass reviews (`35/35` chapters `ok`), full QA tour / cover (`32,677/32,677` strings,
      `24,754/24,754` pages / 0 bad, `0 scenes to re-tour`, `9/9` `inkbox` OK), and 2-pass visual QA
      (`claude:claude-sonnet-5-6`, `298/298` sheets `ok`, `0` issues).
    - Full release gate passed: `build`, `tests` (24 pytest + 34,545 lint), `smoke`, `jp_left` (`0` leftover Japanese
      across `SLPS_029.44` with `0` live vacated xrefs and `44,835` reachable `DATA00.DAT` slots), `qa_gate` (both
      manifests), `page_shots`, `textcover`, `boxes` (`0` problems), `polish`/`bugs` (0 unticked), `readme`,
      `debug_off` (`verify.py` 0 problems), `xdelta3` patch creation, clean-original re-apply + byte-exact compare,
      `patchaudit.py` (`0.0 MB` verbatim, `37.7 MB` carried <= `MAX_CARRY_MB = 40` per D17), and release zip
      `release/Gochachiru_EN_v1.0.zip` (`Gochachiru_EN_v1.0.xdelta` + `README.txt`).
- **Next:** owner review of the calls under "Waiting on the user" (especially D17 `MAX_CARRY_MB = 40` for the 5
  block-spliced STR movies), optional human playtest of `build/gochachiru_en.cue`, and publishing when ready (`gh
  release create` was NOT run).
- **Open bugs:** none.
- **Not verified:** Some layout probes replay geometry in the shared viewer. Check translated text against native
  art and actual variable lengths in the later tour. Pool reachability and growth beyond the original script
  slots are not proven. Keyboard input in the PCSX-Redux window (unattended run; the test needs the desktop's focus; scripted
  input works); the dump's hash against Redump (hashes in `docs/re/disc.md`; `LOGO.STR` is dated 2018).
- **Waiting on the user:** nothing holds up the work. When convenient: open `tools/pcsx/pcsx-redux.exe`, load the disc and
  check the keyboard moves the menus; compare the dump's hashes with Redump. Three calls made without you, change them if
  you disagree before publishing:
  1. `MAX_CARRY_MB = 40` (D17): `Gochachiru_EN_v1.0.xdelta` (29.3 MB) carries `0.0 MB` verbatim and `37.7 MB` total
     across the 5 `mdec.py`-spliced `.STR` movies (`ONI.STR` 12.0 MB incl. ~8 MB trimmed busy blocks from `trim_from=6`,
     `ENDING.STR` 10.0 MB with 0% trimmed, `DKG.STR` 6.6 MB, `CHIRU.STR` 3.7 MB, `OPING.STR` 0.5 MB; `10.1 MB` of the
     STR carry is deterministic PS1 Mode 2 Form 1 sector ECC) + `DATA00.DAT` (4.8 MB). Even without `ONI.STR`, the other
     4 movies + `DATA00.DAT` are 25.6 MB. If you want under 16 MB, `ENDING.STR`/`ONI.STR`/`DKG.STR` would need runtime
     overlays instead of D12/D13 block splicing.
  2. The postcards' unreadable handwriting is filled in by sense (D16 lists the cards).
  3. The trailers keep the *ONI Zero* brush strokes under English subtitles and the brief/sliding captured Japanese game
     screens in *ONI Zero* and *Dragon Knights Glorious* as shown (D13).
