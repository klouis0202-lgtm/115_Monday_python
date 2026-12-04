## Why

玩家已能控制雙方。一般 Windows 權限下已用測試對局確認 Stockfish 19 可從對局端點啟動，但頁面在引擎就緒後尚未請求或顯示目前局面的分析。

## What Changes

- 進入對局與每次成功走棋後，自動分析目前局面，顯示輪到的一方的最佳走法及以白方為基準的局面評分。
- 顯示分析中、失敗與重試狀態，過期結果不得覆蓋目前局面。
- 保留玩家控制雙方及現有合法走棋與引擎資源管理。

## Capabilities

### New Capabilities

- `stockfish-position-analysis`: 使用 Stockfish 分析目前局面並顯示最佳走法、評分及狀態。

### Modified Capabilities

無。

## Impact

- `apps/chess/engine.py`、`apps/chess/gameplay.py`、`apps/chess/urls.py`、`apps/chess/templates/chess/game_detail.html`、`apps/chess/static/chess/js/game_detail.js` 及相關測試。
- 依賴進行中的 `play-both-sides-stockfish` 已實作的棋步保存、引擎啟動與租約；其剩餘整合驗證仍需完成。
