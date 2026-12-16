## Why

玩家控制雙方時只能看到 Stockfish 推薦的單一步。加入候選應手及個別評分，讓玩家每次落子後都能比較下一方的選擇。

## What Changes

- 在棋盤旁顯示輪到的一方最多 3 種候選走法，第一列標示為 Stockfish 最佳，並保留最佳走法的繁體中文解說。
- 每列顯示採用該走法的預估優勢。沿用白方視角的正負分及將殺顯示。
- 開啟進行中的對局及每次合法落子後自動分析已保存局面。候選不足時按實際數量顯示，完局時清除候選。

## Capabilities

### New Capabilities

無。

### Modified Capabilities

- `stockfish-position-analysis` — 在玩家控制雙方的 Stockfish 對局顯示候選應手及個別評分。

## Impact

- `apps/chess/engine.py` 及 `apps/chess/gameplay.py` 的即時分析搜尋和回應。
- `apps/chess/templates/chess/game_detail.html` 及 `apps/chess/static/chess/js/game_detail.js` 的棋盤旁分析區。
