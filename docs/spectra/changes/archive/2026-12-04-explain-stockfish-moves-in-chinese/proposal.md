## Why

棋局分析目前用標準棋譜記法顯示最佳走法。初學者即使看到 `Nf3`，仍可能不知道該移動哪顆棋子。

## What Changes

- 在棋局分析的「最佳走法」下方顯示繁體中文說明，標明輪到的顏色、棋子名稱、起點和終點。
- 說明涵蓋吃子、吃過路兵、升變、王翼與后翼易位、將軍及將殺。
- 保留標準棋譜記法和白方視角的局面評分。

## Capabilities

### New Capabilities

### Modified Capabilities

- `stockfish-position-analysis`：為目前局面的最佳走法顯示繁體中文說明，並隨分析結果一起更新或清除。

## Impact

- `apps/chess/gameplay.py` 的分析回應會加入對應建議棋步的中文說明。
- `apps/chess/templates/chess/game_detail.html` 和 `apps/chess/static/chess/js/game_detail.js` 會顯示和清除說明。
- `apps/chess/test_analysis.py` 會驗證一般走法、特殊走法及既有分析行為。
