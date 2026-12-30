# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `tools/latin.py` | Original bitmap rows drawn for this project | Project licence (LICENSE) | yes | Marker build, all six banks | 15 px high with a one-pixel outline. Fixed 15 px advance in the name-entry font and proportional elsewhere. |
