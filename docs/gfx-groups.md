# Graphics groups

One recipe file `gfx/<group>.tsv` each. Sectors and what they hold: `docs/re/graphics.md`. An image that also exists in
another group's sector is drawn once, by the group named first here (`gfx.py check` with no group names finds doubles).
Wording that sibling games already have: `../pandora-max-series-vol-1-*/gfx/*.tsv` (columns: name, Japanese, English),
`../pandora-max-series-vol-4-*/gfx/*.tsv`, `../pandora-max-series-vol-2-*/gfx/*.json`. Our `glossary.md` wins on names.

| Group | Sectors | Notes |
|---|---|---|
| system | 63925 75931 74848 77506 | title signs, pause menu, options, inventory. Start / Continue; Money, Options, Items, Load Data, Save Data, Shop, Results |
| saves | 37821 37410 37874 32348 38122 | save, load, data convert. "Memory card slot 1/2" for 差込口; Yes / No; "Gender" for 性別 |
| entry | 38049 | name entry. Page tabs かな = ABC, カナ = abc, 英数 = All; legend: ○ Enter, × Delete, L1 R1 Move cursor, L2 R2 Change letters, SELECT Default, START Done |
| maps | 61914 62010 62094 62155 77315 | place signs; day and night variants alike; wording as in `glossary.md` Places |
| shop | 1802 56581 76249 | shop windows and money box |
| endcards | 33041 76191 2841 54593 78028 703 57557 | game over, おしまい = The End, Butch's Big Job Plan title |
| launch | 38108 61419 61462 61499 61536 63762 63802 | minigame launcher, bonus scenario covers |
| intro | 52253-52400 | Dragon Knights prologue strips: one text over many images, read them in order |
| bubbles | 38386-38674 38933 38710 38728 38746 38764 38782 | stage cards of the bubble games |
| foresight | 58466 59098 | card game |
| eat | 58611 59133 61336 58811 58851 | sneak-eating and fishing |
| quiz | 63907 71023 | word tiles and quiz display |
| book | 63286 63314 63356 63421-63751 | Card Book, 29 full-text character cards |
| corner | 57468 77517 61602 | sound test (65 track titles), gallery controls, reader corner menu |
| posts1 posts2 | 61672-61903 65376 | the readers' handwritten postcards (D16: what is guessed), the pub wall |
| titles | 54211 55552 69965 72135 73086 73629 | episode title pieces. The logo ごちゃちる stays as drawn; "Chiru-chan ..." titles are animated piece by piece |
| sfx1 | 1252 1393 1804 2368 2676 2744 54359 54406 54460 54602 54651 54873 54997 | speech bubbles and hand-drawn sounds |
| sfx2 | 55754 55781 55821 55862 55924 55986 56474 56650 56715 56999 57045 57337 57412 59439 59558 60428 | same |
| sfx3 | 70199-70936 71529-73808 74238-74586 76163 77119 77259 77386 78112 78671 | same |
| tr_catch | 64087-65154 | Catch! trailer |
| tr_risutora | 65201-65760 | Layoff Morning trailer |
| tr_rubbish | 66354-67638 | Rubbish Blazon trailer |
| tr_shisha | 67726-68279 | Shisha no Yobu Yakata and Chrysalis of Darkness trailers |
| tr_dkg | 68664-69275 | Dragon Knights Glorious trailer |
| signs | 5504 9532 32801 56622 75990 | signs, the letter, shirt, poster, trailer thumbnails |

Movies (`ENDING.STR` credits, `CHIRU.STR` song, `ONI.STR`, `DKG.STR`, `OPING.STR`) are not recipes: see `docs/re/graphics.md` §5.
