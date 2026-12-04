## Why

目前對局只能查看局面，無法實際走棋或啟動引擎。需要先讓玩家控制雙方，以建立日後電腦對手的基礎。

## What Changes

- 建立對局時顯示「控制雙方」與「電腦控制黑方」；後者標示尚未開放且不得建立該模式。
- 玩家可依標準西洋棋規則輪流控制白黑雙方，保存走法與局面及結束結果。
- 每次進入可用對局時啟動 Stockfish，並清楚呈現啟動失敗；離開時釋放資源。
- 保留既有對局與棋盤方向選擇，既有對局使用控制雙方模式。

## Capabilities

### New Capabilities

- `two-sided-chess-play`: 對局模式選擇、雙方走棋、持久化及 Stockfish 啟動生命週期。

### Modified Capabilities

無。

## Impact

- `apps/chess/models.py`、`apps/chess/forms.py`、`apps/chess/views.py`、`apps/chess/urls.py`、對局模板及靜態資源。
- 棋規驗證套件與 Stockfish 執行檔及部署設定；資料庫遷移與相關測試。
