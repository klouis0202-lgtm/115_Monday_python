## Why

玩家控制雙方的棋局目前只有賽後走勢折線圖。加入「關鍵步」清單後，玩家能直接找出白方和黑方哪些落子值得複習，並了解 Stockfish 判定的原因。

## What Changes

- 在玩家控制雙方的賽後分析中顯示「關鍵步」清單，並讓走勢圖標記連到對應項目。
- 從落子方的角度，用相同標準判定白方與黑方的重大失誤、把握機會和關鍵防守，並標記由落子直接造成的將殺或和棋。清單依棋色說明 Stockfish 判讀，折線以白方為基準。
- 既有棋局在開啟賽後分析時補算關鍵步，沿用相同棋譜及引擎設定下已儲存的有效評估。

## Capabilities

### New Capabilities

### Modified Capabilities

- `post-game-computer-review` 涵蓋玩家控制雙方模式的關鍵步選取、呈現與既有棋局補算。

## Impact

- 分析判定與工作流程涉及 apps/chess/review_moments.py、apps/chess/tasks.py 和 apps/chess/review_store.py。
- 賽後分析請求與顯示涉及 apps/chess/review_views.py、apps/chess/templates/chess/partials/game_review.html 和 apps/chess/static/chess/js/game_review.js。

