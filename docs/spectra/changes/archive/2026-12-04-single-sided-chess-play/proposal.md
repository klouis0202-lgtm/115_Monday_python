## Why

玩家目前只能控制雙方，建立對局表單上的電腦選項仍停用。開放與 Stockfish 對弈，讓玩家能選擇執白或執黑，並按自己的程度選擇棋力。

## What Changes

- 在建立對局時開放「與電腦對弈」，沿用「我方顏色」選擇執白或執黑。
- 人機對局可在建立時選擇「初級」、「中級」或「最高」，預設初級。棋力隨棋局儲存，一局中沿用同一設定。
- 玩家只可替自己走棋。只要對局進行中且輪到電腦，Stockfish 就會以該局的棋力設定為電腦搜尋，伺服器將引擎回傳的走法原樣寫入棋譜。
- 顯示電腦思考狀態。搜尋失敗時保留已儲存的棋局，讓玩家在同一局面重試。
- 「控制雙方」繼續提供現有 Stockfish 分析。

## Capabilities

### New Capabilities

- single-sided-chess-play — 涵蓋人機對弈的棋力選擇、回合、電腦落子與失敗重試。

### Modified Capabilities

- two-sided-chess-play — 建立對局時開放與電腦對弈，並保留既有對局的雙方控制。
- stockfish-position-analysis — 明確限定自動顯示最佳走法的分析功能適用於控制雙方模式。

## Impact

- 建立對局表單與對局資料使用 apps/chess/forms.py、apps/chess/models.py 與 apps/chess/migrations/。
- 人機回合、引擎與路由涉及 apps/chess/gameplay.py、apps/chess/engine.py、apps/chess/urls.py。
- 對局頁涉及 apps/chess/views.py、apps/chess/templates/chess/game_detail.html、apps/chess/static/chess/js/game_detail.js。
