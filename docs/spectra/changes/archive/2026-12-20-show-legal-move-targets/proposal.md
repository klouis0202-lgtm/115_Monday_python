## Why

目前玩家要先嘗試落子，才會收到非法走法的訊息。選取棋子時顯示合法落點，能讓玩家在送出走法前看清楚可走的格子。

## What Changes

- 控制雙方、與電腦對弈和純手動對弈共用合法落點提示。選取目前可操作的棋子時，以圓點標示空格，以外框標示可吃子的落點。
- 再選取同一格可取消，選取另一枚可操作的棋子可切換提示。只有選取合法落點才會進入落子流程。
- 合法落點依目前局面的西洋棋規則計算。人機對弈只在玩家回合顯示提示，已完局的棋盤不顯示提示。

## Capabilities

### New Capabilities

- `legal-move-targets`：定義各即時對弈模式共用的合法落點、選取與清除行為。

### Modified Capabilities

無。既有對弈模式的走棋規則、回合與落子驗證維持原有契約。

## Impact

- 對局頁面伺服器資料與呈現涉及 apps/chess/views.py、apps/chess/board.py、apps/chess/templates/chess/game_detail.html。
- 棋盤互動與外觀涉及 apps/chess/static/chess/js/game_detail.js 及對弈頁使用的樣式。
- 沿用 python-chess 和既有落子端點，無資料庫遷移或新增相依套件。
