## Why

玩家在兩種現有模式嘗試非法走法時，提示與棋格資訊共用同一區，容易漏看。玩家也需要在自己的已結束對局逐步複盤，並能選擇全程由人走棋、完局後才使用 Stockfish 做賽後分析的模式。

## What Changes

- 所有可走棋模式共用明顯的棋盤旁警告。非法走法維持目前局面並提示玩家重新選擇，舊局面或輪到電腦時顯示各自的狀態。
- 建立對局時新增「純手動對弈」，由使用者輪流操作白黑雙方。進行中的純手動對局使用標準棋規與棋譜紀錄。Stockfish 僅用於完局後的背景分析。
- 所有模式的完局詳情可從起始局面逐步複盤。三種模式均使用 Stockfish 賽後分析，並保留可從棋譜取得的事件。點選走勢圖下的分析關鍵步或複盤中的棋步事件，開啟該步之後的局面。

## Capabilities

### New Capabilities

- `chess-post-game-replay` 提供擁有者的逐步複盤、棋譜摘要和事件定位。

### Modified Capabilities

- `two-sided-chess-play` 增加純手動模式、所有模式的走法警告及引擎啟動範圍。

- `post-game-computer-review` 將純手動完局納入賽後引擎分析，並提供關鍵步跳轉。

## Impact

- apps/chess/models.py、apps/chess/forms.py、apps/chess/migrations/ 和 apps/chess/templates/chess/room_detail.html 提供新模式的持久化與選擇。
- apps/chess/gameplay.py、apps/chess/views.py、apps/chess/templates/chess/game_detail.html 和 apps/chess/static/chess/js/game_detail.js 處理落子警告與新模式的引擎隔離。
- apps/chess/board.py、apps/chess/review.py、apps/chess/urls.py 和 apps/chess/templates/chess/ 提供私有複盤及棋譜分析，沿用已有重播控制。測試涵蓋三種模式、分析不可用時的複盤和純手動進行中零引擎呼叫，以及完局後的排程和定位。
