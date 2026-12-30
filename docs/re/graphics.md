# Graphics text survey

All findings below are **verified** by unpacking all **1,005 `VRAM` packs** (`6,477` TIMs; `4,752` non-empty unique
TIMs by CLUT+pixels) from `DATA00.DAT`, visually inspecting **100% of all 4,752 unique TIMs** across 79 contact sheets
(`work/recon/vram_sheets/ui_00..36`, `large_00..40`, `tiny_00`), inspecting sample frame sheets of all **6 `.STR` FMVs**
(`work/recon/str_sheets/`), and verifying boot/title/load screens live in PCSX-Redux (`work/recon/emu_verify/sheet.png`).

Per **D3** (Credits: English) and **D5** (Graphics text: translate titles, menus, banners, and cards; original Japanese
logo stays only if there is no official English version), every category below is in scope unless noted.

## Format summary
- Every 2D graphic asset is an uncompressed PS1 `.TIM` (4bpp or 8bpp) inside a `VRAM` container (`docs/re/archives.md`).
- 3,734 of 6,477 TIMs have `has_clut == 0` and reuse a CLUT uploaded by an earlier TIM in the same `VRAM` pack; preserve
  palette indices and verify every highlight/selected state in-game.
- Many UI/card/SFX TIMs are duplicated across `VRAM` packs (`x2..x21`); Phase 6/7 redraws MUST patch every identical
  copy in `DATA00.DAT` (track by TIM content hash in `tools/gfx.py`).

---

## 1. Core game UI, title, menus, shops, maps, and system screens (HIGH PRIORITY)

| Screen / Element | VRAM sector(s) | Tile indices & sizes | Japanese text | Notes |
|---|---|---|---|---|
| **Title screen** | `s63925` | `_42, _43` (80×72 signboards) | `はじめから`, `つづきから` | `PANDORA MAX SERIES Vol.5` (`_35`) and `©PANDORA BOX` (`_36`) are already English. Main `ごちゃちる` logo (`s54211_41`, 248×120 x6) has no official EN logo — keep logo per D5 unless redrawn. |
| **Main Pause / System Menu** | `s75931` | `_3` (32×16), `_5` (80×16), `_6` (72×16), `_7` (96×24), `_8` (104×24), `_9` (64×16), `_10` (32×16) | `所持金`, `オプション`, `アイテム`, `データロード`, `データセーブ`, `ショップ`, `成績` | Core hub menu. |
| **Save / Load UI (Main Gochachiru)** | `s37821` | `_23, _24` (168×32), `_28` (24×16), `_38` (64×56) | `データセーブ`, `データロード`, `性別`, `はい / いいえ` | `MONEY`, `TIME`, `NO.1..15`, `SLOT1`, `SLOT2` already English. Live-verified on boot route. |
| **Save / Load UI (Alt #1 — Wood/DKG style)** | `s37410` | `_1, _2` (72×20), `_7` (144×56), `_12` (144×20), `_15` (128×48) | `差込口1`, `差込口2`, `エンディング`, `はい / いいえ`, `キャラクター選択画面に戻りますか？` | `SAVE`, `LOAD`, `TIME`, `NO.` already English. |
| **Save / Load UI (Alt #2 — Green/Catch style)** | `s37874` | `_5, _11` (80×40), `_13, _14` (80×40), `_16` (88×16) | `差込口1 / 差込口2`, `はい / いいえ` (2 states), `エンディング` | `SAVE`, `LOAD`, `TIME`, `NO.`, `CONVERT` already English. |
| **Options screen** | `s74848` | `_7` (64×24), `_8` (96×24), `_9` (96×24), `_10` (56×16), `_13` (96×24), `_14` (56×16), `_16` (48×24), `_17` (64×24), `_18` (64×24), `_21` (128×24) | `SE音量`, `BGM音量`, `選択肢色変更`, `ステレオ`, `メッセージ速度`, `モノラル`, `決定`, `振動設定`, `サウンド`, `オプション` | `SLOW`, `FAST`, `MAX`, `MIN`, `NORMAL`, `OFF`, `ON` already English. |
| **Name Entry screen** | `s38049` | `_0..2` (40×24), `_3` (64×64), `_4` (248×54), `_15` (72×64), `_17, _18` (168×64), `_21` (80×64), `_22` (88×64) | `カナ`, `かな`, `英数`; `これで決定 / はい`, `しますか？ / いいえ`; button guide bar (`○ 入力 × 削除 L1 R1 カーソル移動 L2 R2 文字種変更 SELECT デフォルト START 決定`); `入力された名前は無効です。正しく入力してください`; `名前を入力してください`; `あだ名を入力してください` | Coordinate with Phase 5 English name-entry plan. |
| **Data Convert UI** | `s32348`, `s38122` | `s32348`: `_3` (56×32), `_18` (32×16), `_19` (48×16); `s38122`: `_0, _21..23, _36` (144×16), `_15, _37` (48×16), `_28` (56×32), `_29` (56×16), `_41` (216×48), `_42` (120×16) | `コンバート`, `はい / いいえ`, `死者の呼ぶ館のデータ`, `ドラゴンナイツ・グロリアスのデータ`, `ラビッシュ・ブレイズンのデータ`, `Catch!〜気持ちセンセーション〜のデータ`, `メモリカードを抜かないで下さい`, `データコンバートへ`, `「Catch!〜気持ちセンセーション〜」のデータが入ったメモリーカードを選択して下さい`, `パンドラ殿スペシャルサービス券` | `SLOT1`/`SLOT2` already English. |
| **Shop UI & Money HUD** | `s1802`, `s38122`, `s56581`, `s76249` | `s1802_2` (32×16 x2); `s38122`: `_1` (24×16), `_2, _3` (32×16), `_9` (112×16), `_10..12` (24×8); `s56581`: `_3, _11, _12` (24×16), `_6` (48×16), `_13` (32×16), `_18` (48×80), `_19, _20` (128×16), `_21` (176×80), `_22` (40×16); `s76249_0` (112×24) | `所持金`, `合計`, `所持数`, `いくつ買いますか？`, `いくつ売りますか？`, `あいてむ`, `ぷらいす`, `すとっく`, `ストック`, `アイテム`, `かう`, `うる`, `やめる`, `食材 / 調味料 / エサ / ミニゲーム / 福袋`, `楽器` | Multiple shop/HUD variants share `所持金` and `ストック`. |
| **Inventory / Item List HUD** | `s77506` | `_8` (72×16), `_9` (48×16) | `持ちもの一覧`, `もちもの` | |
| **Town / District Maps** | `s61914`, `s62010`, `s62094`, `s62155` | ~27 location plaques (72×24, x2 copies for several) | `繁華街マップへ`, `オムレツ山`, `チルの家`, `ブッチの家`, `住宅街マップへ`, `ツララ山`, `ごちゃ村役場`, `アンティークショップ`, `デスコ`, `マンガ喫茶`, `映画館`, `コンサートホール`, `寿司屋`, `全体マップへ`, `スーパーごちゃごちゃ`, `レストラン・チャマ`, `諸語道場`, `病院`, `山田先生の家`, `探偵事務所`, etc. | `s62155_11..16` are dark/night variants (share CLUT). |
| **Location Warp / List Menu** | `s77315` | `_4` (80×96), `_5` (80×96), `_6` (80×96) | 3 vertical columns listing all village locations (`チルの家`, `ブッチの家`, `ごちゃ村役場`, `マンガ喫茶`, `アンティークショップ`, `山田先生の家`, `探偵事務所`, `病院`, `スーパーごちゃごちゃ`, `諸語道場`, `レストラン・チャマ`, `寿司屋`, `映画館`, `デスコ`, `コンサートホール`, etc.) | |
| **Game Over screens** | `s33041`, `s76191` | `s33041_0` (96×224), `_1` (224×224); `s76191_31, _32` (80×16), `_33` (128×32) | `げ～む お～ば～`, `～ば～ / ～びり～ / げ～むお～` | `s33059_0` (`GAME OVER`) is already English. |

---

## 2. Minigames, stage cards, and bonus scenarios

| Mode | VRAM sector(s) | Tile indices & sizes | Japanese text | Notes |
|---|---|---|---|---|
| **Minigame Launcher / Omake Menu** | `s38108` | `_0..7` (72×16 active/inactive pairs), `_15` (72×56), `_17` (56×32) | `あわちる`, `つりゲーム`, `フォーサイト`, `盗み食い`, `データを読み込んでいます`, `終了` | `EXIT` (`_19`) already English. |
| **Awachiru (Bubble) Stage Cards & HUD** | `s38386..s38674` (9 packs), `s38933` | 9 full-screen cards (320×224); `s38933_4` (80×40 x2), `_5` (176×64), `_6` (80×16) | `ステージ1 これが入り口？` .. `ラストステージ これが大広間？`; HUD: `残り`, `ステージクリア! / ゲ～ムオ～バ～`, `スコア / ハイスコア` | `s38940_5,6` (`STAGE CLEAR / GAME OVER`, `SCORE / HIGH SCORE`) already English! |
| **Shisha (Horror) Stage Cards** | `s38710`, `s38728`, `s38746`, `s38764`, `s38782` | 5 pairs (`_0` 96×224 + `_1` 224×224) | `STAGE ONE 一幕「そこに直樹さんの姿はなくて」` .. `STAGE FIVE 最終話「あの人のせいですわ！」` | Split into left 224px + right 96px TIMs. |
| **Foresight Minigame** | `s58466`, `s59098` | `s58466`: `_2` (48×48 x2), `_8` (56×72), `_23` (96×72 x2), `_24` (176×48), `_25` (112×56 x2), `_26` (96×16 x2), `_27` (144×24 x2); `s59098`: `_8` (56×72), `_24` (176×48) | `ノーマル / リメインズ / トランス`; opponents (`チル / イタチ兄 / 山崎先生 / ドムドム / Dr.アチャラ / どくへび師匠`, `スパイラル / ターレス / ステイン / フォルミナス`); `勝ちッ！ / 負けッ！ / 引き分け`; `チルちゃんの勝ちです。 / 負けです。`; `スパイラルの勝ちです / 負けです`; `予想札決定です / 予想札を選んでください`; `ゲーム開始！`; `引き分けです。` | |
| **Sneak-Eating (`盗み食い`) Minigame** | `s58611`, `s59133`, `s61336` | `s58611_29` (256×193), `_30` (256×185), `_57` (232×160 x2); `s59133_46` (224×128); `s61336_3` (80×176) | `ハジメです。`, `オワリです。`, `メーデー!!`, `始めですわ / 終わり`, `ぬすみ食い作戦` | |
| **Fishing (`つりゲーム`) Minigame** | `s58811`, `s58851` | `s58811`: `_19` (112×16 x2), `_22` (72×48 x2), `_24` (120×24 x3), `_28..30, _32, _33` (splash SFX); `s58851_4` (96×16) | `アイテム / 個数`, `ただ今のエサ`, `はい / いいえ`, `今 釣れたモノ：`, splash SFX (`ざっぱーん`, `ぼちゃ`, `ぼちゃん`) | `HIT!` (`s58811_27`) already English. |
| **Quiz / Word Guessing Minigame** | `s63907`, `s71023` | `s63907`: `_4.._32` + `_43.._62` (~50 tiles, 32×16 to 72×16); `s71023`: `_24` (48×16 x5), `_25` (128×104 x5), `_26` (24×16 x5), `_31` (120×184 x5), `_32` (40×16 x5) | Categories (`スポーツ`, `残り 回`, `食べ物`, `あそび`, `欲しい物`), `1番..4番`, ~40 word tiles (`MDラジカセ`, `インターネット`, `おにぎり`, `お刺身`, ..., `冷蔵庫`, `餃子`); Quiz HUD (`秒 / 問 / 回`, `問題`, `合計`, `総枚数`, `開始 / 終了 / 正解 / 不正解`) | |
| **Butchi's Job (`ブッチのお仕事大作戦`)** | `s57557`, `s78028` | `s57557_11` (240×104); `s78028_15` (248×36), `_16` (48×36) | `ブッチのお仕事大作戦` title banner & header | `PRESS START` (`s57557_22`) already English. |
| **Bonus Scenarios / Crossover Launchers** | `s61419`, `s61462`, `s61499`, `s61536`, `s63762`, `s63802`, `s52253..s52400` | Launcher buttons (`スタート` / `EXIT`); `s61462_0` (320×224), `s61499_0` (320×224), `s63762_1,4` (`戻る`, `はじめから`), `s52253..s52400` (~45 story caption strips) | `スタート`, `戻る`, `はじめから`; `Dragon Knights Glorious 特別編・ティナの1分クッキング♥`; `美沙の呼ぶ館`; DKG 800-years-ago prologue narration strips (`800年前。カーペクス山より、...`, `男は初めて / 己の中に漢を宿す`, `『戦う勇気、何事にも受け止める優しさを忘れることなかれ、…』`) | Also `s703_0` (`美沙の呼ぶ館 完` ending card). |

---

## 3. Sound Test, Gallery, Character Encyclopedia, and Information Corner

| Mode | VRAM sector(s) | Tile count / indices | Japanese text | Notes |
|---|---|---|---|---|
| **Sound Test** | `s57468` | `_20` (160×24), `_27.._31` (5 sheets, 112×240), `_32.._33` (2 sheets, 112×120) | `サウンドテスト` + ~65 BGM track titles rendered as TIM image sheets | |
| **Character Encyclopedia / Card Book** | `s63286`, `s63314`, `s63356`, `s63421..s63751` (29 packs) | `s63286_0` (216×24), `_2` (192×128); `s63314_3,4`; `s63356_0,1` (136×256), `_8, _10, _12`; 29 bio cards `s63421..s63751` (136×72 each) | `キャラクター図鑑カードブック`, series list (`ドラゴンナイツ・グロリアス`, `死者の呼ぶ館`, `ラビッシュブレイズン`, `Catch!〜気持ちセンセーション〜`, ...), `決定`, `読んだ！`, `達成度`, 29 character index entries (`ギルティ編`..`院長編`), and **29 full paragraph character bios** (`グリッケン・バックファイア...` .. `クリスチアーネ・ウルビス...`) | `NEW!`, `EXIT`, `SPECIAL` already English. |
| **Gallery / Viewer Controls** | `s77517` | `_4` (128×16), `_6` (56×16), `_7` (256×16) | `メッセージ消去`, `もどる`, `メッセージ表示 アイコン消去` | |
| **Information / Fan Mail Corner** | `s61602`, `s61672..s61903` | `s61602`: `_1.._8, _13, _14` (10 menu banners); `s61672..s61903`: 22 fan-art postcards (120×176) | `あなたのお便り待ってます！`, `イラストギャラリー`, `インフォメーション`, `おたよりコーナー`, `こんなコーナー募集`, `なんでも自慢！`, `パンドラ編集部への伝言板`, `応募の決まり`, `募集告知`. Note: `s61672..s61903` are scanned reader fan-art postcards with handwritten Japanese notes (confirm scope/translation approach in Phase 6). | |

---

## 4. Episode Title Cards, End Cards, Comic SFX, and Promo Trailers

| Content | VRAM sector(s) | Approx. text tiles | Summary |
|---|---|---|---|
| **Episode Title Cards & Lists** | `s54211_80,83,84,91,92`, `s55552_84,85`, `s69965_91,92`, `s72135_80,83..86`, `s73086_3..8`, `s73629_91,92` | ~22 tiles | Animated episode title word pieces (`チルちゃん、推理するの巻`, `踊りに行く`, `冷蔵庫を買う`, `チルちゃん、魔法を覚えるの巻`, `絵を描く`) + 6 episode title banners (`s73086_3..8`). |
| **Episode End Cards (`おしまい`)** | `s2841_0` (256×96 x2), `s54593_5` (248×96), `s78028_17` + `_23` (112×96 each) | 4 tiles | Colorful cartoon `おしまい` ("The End") banners. |
| **Cartoon Speech Bubbles & Hand-Drawn SFX** | `s1252_8,25`, `s1393_16,26,38`, `s1804_14`, `s2368_16`, `s2676_0,19,25`, `s2744_33..35`, `s2841_9,10`, `s54359_14`, `s54406_0,1`, `s54460_15..17,27,37,39`, `s54602_9,10,13,14`, `s54651_1,3`, `s54873_12`, `s54997_15..18,26,27`, `s55754_5,6`, `s55781_1..5`, `s55821_14`, `s55862_2,3,20,22`, `s55924_5,7,9`, `s55986_14,16`, `s56474_27,58,59`, `s56650_0,1,3`, `s56715_1..3`, `s56999_20`, `s57045_14,21`, `s57337_31`, `s57412_3`, `s57557_4`, `s59439_10`, `s59558_0`, `s60428_47..49`, `s70199_2..4`, `s70255_0,5,6,11,12`, `s70306_1,3,4`, `s70473_1,2`, `s70612_0`, `s70707_1`, `s70759_4,12,15,16`, `s70877_21,23,28`, `s70936_0,4,9`, `s71529_12`, `s72080_21`, `s72383_19`, `s72421_0,8,11,12`, `s72540_14,23`, `s72580_0`, `s72644_0..3,11,12`, `s72715_9,18`, `s72750_0`, `s72978_17`, `s73808_1`, `s74238_13`, `s74289_5`, `s74415_6,8`, `s74503_2,5`, `s74586_0,2`, `s76163_0`, `s77119_0`, `s77259_0`, `s77386_14,30`, `s78112_33,35`, `s78671_3..5` | ~115 tiles | Animated manga-style SFX & speech callouts across Gochachiru story cutscenes (`交渉決裂`, `そして・・・`, `みなさ～ん！`, `おいしいっ`, `ピンポーン`, `がぶり`, `ぼて`, `きゃー`, `だして`, `ふかづめ`, `ゴゴゴ`, etc.). |
| **Promo Trailers (5 games)** | *Catch!*: `s64087..s65154`<br>*Risutora no Asa*: `s65201..s65760`<br>*Rubbish Blazon*: `s66354..s67638`<br>*Shisha no Yobu Yakata* & *Yami no Sanagi*: `s67726..s68279`<br>*DKG*: `s68664..s69275` | ~280 tiles total | Captions, calligraphy banners, character bios, prices (`予価 1,980円`, `価格 1,980円`, `大好評発売中`), and logos across all Omake promo trailers. |

---

## 5. Environmental Signs & FMV Movies (`.STR`)

| Asset | Source | Details |
|---|---|---|
| **Environmental signs & CG props** | `s5504_0` (school gate `紫明院学園`), `s9532_0` (letter CG `とんぺい ひろしより`), `s32801_0`/`s32823_0`/`s32844_0` (gym shirt `岩清水`), `s55552_93` (`デスコ` building sign), `s56622_0` (poster), `s75990_2..9` (8 small trailer menu thumbnails) | Embedded in backgrounds/portraits/props; prioritize readable foreground props like `s9532_0` letter CG. |
| **`LOGO.STR`** | `work/disc/tree/LOGO.STR` (350 frames, 320×240) | **English only** (`PANDORA BOX CREATIVE OFFICE`) — no changes needed. |
| **`OPING.STR`** | `work/disc/tree/OPING.STR` (1,400 frames, 320×240) | Cute opening animation with `ごちゃちる` logo and a brief `工事中` sign; no burnt-in lyric subtitles. Check audio for voiced lyrics in Phase 6 (runtime subtitle overlay vs STR re-encode). |
| **`ENDING.STR`** | `work/disc/tree/ENDING.STR` (3,810 frames, 320×240) | **Ending Staff Roll / Credits** (in scope per **D3**!). Scrolling Japanese credits burnt into the right half of the video. Note `patchaudit.py`'s 16 MB carry limit for re-encoded `.STR` movies: evaluate selective macroblock re-encoding vs runtime overlay / owner ruling in Phase 6/7. |
| **`CHIRU.STR`** | `work/disc/tree/CHIRU.STR` (1,060 frames, 320×224) | *Chiru-chan Drawing Song* (`チルちゃん絵描き歌`): voiced song with burnt-in Japanese title card and hiragana lyrics at bottom. |
| **`ONI.STR`** | `work/disc/tree/ONI.STR` (3,000 frames, 256×192) | *ONI Zero ~Fukkatsu~* promo trailer with scrolling vertical Japanese narration & character calligraphy. |
| **`DKG.STR`** | `work/disc/tree/DKG.STR` (1,347 frames, 320×240) | *Dragon Knights Glorious* promo trailer with burnt-in Japanese captions (`定価1980円`, `好評発売中`). |
