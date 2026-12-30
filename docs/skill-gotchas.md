# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- `references/setup.md`: the GUI keyboard check can't be done unattended: the PCSX-Redux window pauses without focus, so testing it takes over the desktop. Vol. 4 and Vol. 5 both left it unverified; `doctor.py` doesn't cover it.
- `references/setup.md`: a sibling repo of the same series gives `build.py`, `check.py` and the disc tests nearly unchanged (only the dump name, output name and sizes differ): copy from its phase-0 commit, not its working tree.
- `references/pipeline.md` (Extract): a byte roundtrip alone missed `^R11` decoding as `^{R1}1`. Give two-byte command prefixes priority over ASCII and assert their decoded spelling.
- `references/platform-ps1.md`: Gochachiru's help lists include halfword-aligned targets with zero padding. Save slot numbers run straight into the BISLPS identifier, and several staging addresses can share one NUL.
- `references/pipeline.md` (Marker): an op 30 window can be wider than its painted panel, and the engine checks x before adding the next glyph. Use both an in-context shot and the measured sprite advances. Name keyboards have separate backing arrays in a different order than their display columns.
- `references/platform-ps1.md`: mkpsxiso reports “Cannot open or create output image file” if a separate proof run still holds the same BIN. Finish that emulator run before rebuilding.
