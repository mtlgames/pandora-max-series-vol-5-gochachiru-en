# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `tools/latin.py` | Original bitmap rows drawn for this project | MIT, same as repository (`LICENSE`) | yes | Dialogue, menus, name entry (all six font banks) | 15 px high with a one-pixel outline. Fixed 15 px advance in the name-entry font (`sec 38025`) and proportional elsewhere. |
| `fonts/LiberationSans-Bold.ttf`, `LiberationSans-Regular.ttf`, `LiberationSerif-Bold.ttf`, `LiberationSerif-Regular.ttf` | https://github.com/liberationfonts/liberation-fonts (2.1.5) | OFL 1.1 (`fonts/Liberation-LICENSE.txt`) | yes | Redrawn graphics labels, UI panels, movie subtitles and credits | none |
| `fonts/LiberationSansNarrow-Bold.ttf` | https://github.com/liberationfonts/liberation-sans-narrow (1.07.5) | GPL v2 with font exception (`fonts/LiberationSansNarrow-License.txt`) | yes, as drawn pixels | Narrow graphics labels and titles | none |
| `fonts/Anton-Regular.ttf` | https://github.com/google/fonts (`ofl/anton`) | OFL 1.1 (`fonts/anton-OFL.txt`) | yes | Heavy headline graphics and promo banners | none |
| `fonts/Bangers-Regular.ttf` | https://github.com/google/fonts (`ofl/bangers`) | OFL 1.1 (`fonts/bangers-OFL.txt`) | yes | Comic sound effects and splash text | none |
| `fonts/ComicNeue-Bold.ttf` | https://github.com/google/fonts (`ofl/comicneue`) | OFL 1.1 (`fonts/comicneue-OFL.txt`) | yes | Hand-lettered bubbles, captions, and village signs | none |
| `fonts/LilitaOne-Regular.ttf` | https://github.com/google/fonts (`ofl/lilitaone`) | OFL 1.1 (`fonts/lilitaone-OFL.txt`) | yes | Playful village/episode title graphics | none |
| `fonts/PatrickHand-Regular.ttf` | https://github.com/google/fonts (`ofl/patrickhand`) | OFL 1.1 (`fonts/patrickhand-OFL.txt`) | yes | Handwritten notes and reader postcards | none |

The build also reads existing glyphs from the player's verified disc (punctuation, symbols, icons). No original bitmap sheet is tracked in the repository.
