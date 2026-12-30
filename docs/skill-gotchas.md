# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- `references/setup.md`: the GUI keyboard check can't be done unattended: the PCSX-Redux window pauses without focus, so testing it takes over the desktop. Vol. 4 and Vol. 5 both left it unverified; `doctor.py` doesn't cover it.
- `references/setup.md`: a sibling repo of the same series gives `build.py`, `check.py` and the disc tests nearly unchanged (only the dump name, output name and sizes differ): copy from its phase-0 commit, not its working tree.
