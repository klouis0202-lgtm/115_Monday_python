## Why

群組成員讀到賽後關鍵步時，需要能直接查看那一手的棋盤局面。與電腦對弈的玩家需要自己決定何時查看提示，初次到訪的使用者也需要能從首頁直接查閱西洋棋規則。

## What Changes

- 在群組共享棋譜的賽後回顧中，讓有權查看這筆分享的成員點選關鍵步，直接跳到同頁棋盤上該步落子後的局面。
- 在進行中的人機對局提供「顯示 Stockfish 建議」及「隱藏 Stockfish 建議」按鈕。進入對局時預設隱藏，在同一分頁的該局保留玩家選擇。Stockfish 依原有難度替電腦走棋，完局後依既有流程提供賽後分析。
- 在公開首頁新增「西洋棋規則講解」入口，連到免登入的繁體中文頁面，涵蓋標準西洋棋的走棋、勝負和棋及正式棋賽規則。

## Capabilities

### New Capabilities

- `public-chess-rules` — 從公開首頁進入的標準西洋棋規則講解。

### Modified Capabilities

- `group-shared-games` — 共享棋譜的賽後關鍵步可以定位同頁棋盤。
- `stockfish-position-analysis` — 人機對局的玩家回合由按鈕控制是否請求和顯示即時建議。

## Impact

- 群組共享棋譜與賽後回顧涉及 apps/chess/templates/chess/group_game_replay.html、apps/chess/templates/chess/partials/game_review.html、apps/chess/static/chess/js/game_review.js 和 apps/chess/static/chess/js/group_game_replay.js。
- 人機對局的提示控制涉及 apps/chess/templates/chess/game_detail.html、apps/chess/static/chess/js/game_detail.js 及對局頁的前端測試。
- 公開規則頁涉及 apps/core/urls.py、apps/core/views.py、apps/core/templates/core/home.html 及新增的規則頁模板。
