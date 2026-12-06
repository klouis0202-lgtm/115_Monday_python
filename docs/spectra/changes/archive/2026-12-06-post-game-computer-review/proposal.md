## Why

人機對弈結束後，玩家目前只能查看最後的棋盤和結果，難以找出優劣何時改變。整局走勢能保留前後脈絡，關鍵步說明則讓玩家看懂重大失誤、機會與有效防守。

## What Changes

- 在已結束的人機對弈頁加入玩家視角的 Stockfish 整局走勢，納入起始局面及雙方每次落子後的評估。
- 圖上標記與圖下清單共用同一批入選落子，涵蓋玩家的重大失誤及其他實質改變或維持局勢的關鍵決策。
- 只為入選落子產生回合、執棋方、走法與影響的說明，區分棋譜事實和引擎推測。
- 先顯示已儲存的對局結果，再提供賽後分析進度、缺漏提示與重試。將殺評估和實戰終局採獨立表示。

## Capabilities

### New Capabilities

- `post-game-computer-review` — 已結束的人機對弈提供逐步評估走勢與精選關鍵步。

### Modified Capabilities

## Impact

- `apps/chess/gameplay.py`、`apps/chess/engine.py` 和 `apps/chess/models.py` 提供棋譜重播、Stockfish 搜尋和對局資料。
- `apps/chess/views.py`、`apps/chess/urls.py`、`apps/chess/templates/chess/game_detail.html` 和對應前端資源提供賽後回顧及分析進度。
- 賽後批次搜尋使用獨立於走棋流程的背景工作與資源預算。可使用現有的 Django、Celery 與 Redis 基礎設施。
