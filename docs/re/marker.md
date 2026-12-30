# English marker image and window measurements

Run `python -X utf8 tools/marker_gate.py` from the root. For a disc alone use
`python -X utf8 tools/build.py --marker`. These commands target `build/marker.cue`
and leave the identity and normal build paths separate. Stop the emulator before
rebuilding. PCSX-Redux holds the BIN open on Windows.

## Encoding and IDs

The game already indexes two-byte glyphs. The VM, array strides, name fields and
byte counters can stay intact. `tools/latin.py` provides printable ASCII as
two-byte codes, including proportional space. The six extra slots 81AD through
81B2 hold space, double quote, apostrophe, hyphen, tilde and at-sign. 8197 still
means heart, and 8140 remains a full-width space. The 15-pixel keyboard font at
sector 38025 is fixed pitch. All other banks use the same new advances. Pack the
existing glyphs and the new Latin designs once per distinct bitmap and rebuild
both the standard and custom offsets. No MIPS patch or new allocation is needed.

The marker manifest is `work/marker/map.tsv`. Its first data line is number 1.
Encode the number in base 62 using A–Z, a–z, 0–9, left padded with A to three
places. A run of five or more glyphs gets brackets. Shorter runs carry the same
code without brackets or just the last one or two digits. Use the script, nearby
markers and the manifest to disambiguate those. The mixed nine-byte developer
label ends in an extra zero. The game-written memory card uses a decimal tag
and actual full-width Shift-JIS since the console doesn't load these fonts.

The marker preserves commands, variables and button glyphs. The fixed name
samples include odd-length names. Their spellings are test inputs only. The
keyboard has three backing arrays per bank, while the painted kana pages have
three columns each. `grid_rows` generates both orders together. The live test
selects A and B over the first two letters of Family. The conversion lists also
carry test markers. Final input design, menu art and terminology belong to the
translation pass.

## Scope and budgets

`tools/windows.py` projects the original banks into `work/marker/text.tsv`.
It skips the 19,310 data records, 4,187 command, spacer or icon records without
substitutable text, and 15 backing arrays. Keep those intact in translation.
Use the source JSON and the marker manifest together. A status of todo alone
does not imply a prose line. Variable-only lines still consume width. Resolve
help counters to a single digit and allow a signed 16-bit number elsewhere.
The two placements of a card biography or reader caption share one source.
The second placement has suffix #2. Use the stricter width if placement is unknown.
Some pooled strings are unused duplicates. The gate accounts for them but cannot
establish reachability.

The window allocator at 80159224 reads x, y, width, height after `30 0a 00 00`.
The alternate mode can fetch variables. The game copies width to +1090, checks
it against the **previous** x at 8015c254, then adds the glyph width and signed
character spacing at 8015c988. A successful draw can still cross the border.
Pre-wrap words in English with ^m. Keep space on the final line for the animated
wait indicator. In the main wood frame, text begins at (30,162) and should end
before x=286. A 17-pixel line pitch allows three rows, including a speaker line.
The separate crossover speaker strip starts at x=16 and ends at the bevel near
x=96. Treat the eight editable name cells separately from translated speaker
labels. Preserve menu option counts, page pauses and the number of options
allocated by the individual opening command.

`docs/boxes.tsv` records the pixel budget, proof shot, rows, screen origin and
wrap width. There are two kinds of evidence.

- `work/marker/live/<scene>/` contains routed screenshots and actual op 30
  measurements in log.txt. Examples include card columns at 39 and 181,
  the quiz at (80,12) and (74 or 75,150..198), the save list at (125,58),
  and the fifth halfword-aligned help page at (32,28). The 53 cold boots in
  `work/marker/tour/` also include graphic-only screens. Japanese artwork is
  covered separately by the graphics survey.
- `work/marker/proof/` isolates each layout in the game's live op 30 renderer
  at Chiru's house. The host background stays visible. These are conservative
  tested rectangles, including for parent-relative windows, not screenshots
  of every original background. The viewer writes the window geometry,
  draws a numbered sample at the exact budget on every row and measures
  advance, vertical displacement, sprite count and the page wait. Fixed
  fields use explicit pitch. Card title storage is independently checked by
  writing and verifying an actual memory card. The glyph pages cover 95
  printable characters and consecutive spaces. Separate probes exercise
  every ^N selector found in the source. The pages case appends two
  full pages and then a short line in one buffer, using ^l between pages.

The script loader retains all original addresses and sector counts. Staging
is checked by matching the destinations of 30 17 and 30 1d to the display
operands, including the 40-byte speaker slices. In 57111 the jump tables
after 8e64 call digit and dish alternatives that return with 04 02. Summing
the whole set as a single sentence falsely exceeds 4,776 bytes. The measured
linear runs are a regression check for this same-length image. They are not
a control-flow proof for arbitrary growth. Re-evaluate concatenation, dynamic
variables, wrapping and the longest translated pages before insertion.
Translation can require relocating text or changing the engine. The current
byte lengths are not instructions to abbreviate.

The gate hashes its inputs and generated evidence. A changed image invalidates
the boots. A changed budget invalidates the probes. Missing evidence is
regenerated. Neither the box check nor the scene flags can detect missing
extractor entries, collisions with unvisited artwork, or all gameplay paths.
The translated tour and independent visual review are still required.
