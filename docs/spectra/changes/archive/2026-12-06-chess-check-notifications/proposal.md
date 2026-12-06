## Why

玩家落子後可能只看到棋盤換位，沒有立即察覺白方或黑方已被將軍，或棋局已經將死。

## What Changes

- 雙方對弈與人機對弈落子後，在更新後的棋盤上顯示將軍或將死提示，並在顯示 2 秒後自動關閉。
- 將軍提示指出受威脅的一方，玩家可在提示期間照常應手。將死提示指出獲勝的一方，每步只顯示一則提示。
- 將死時先顯示提示，再開啟該局原本會自動開啟的賽後回顧。

## Capabilities

### New Capabilities

### Modified Capabilities

- `two-sided-chess-play`: 白方或黑方落子造成將軍或將死時顯示提示。
- `single-sided-chess-play`: 玩家或電腦落子造成將軍或將死時顯示提示。
- `post-game-computer-review`: 兩種對弈模式都在將死提示關閉後自動開啟賽後回顧。

## Impact

- 共用落子回應位於 apps/chess/gameplay.py。
- 對局頁提示與重載流程涉及 apps/chess/templates/chess/game_detail.html 和 apps/chess/static/chess/js/game_detail.js。
- 賽後回顧的自動開啟時機涉及 apps/chess/static/chess/js/game_review.js。
