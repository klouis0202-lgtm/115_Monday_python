## 1. 產生中文走法說明

- [x] 1.1 依「伺服器從合法棋步產生說明」的做法，在 `engine_analysis` 成功回應加入 `move_description`，保留原有走法與白方視角評分欄位。擴充 `apps/chess/test_analysis.py`，用固定局面與模擬引擎驗證白黑一般走法、吃子、吃過路兵、含吃子的升變、雙側易位、將軍與一步將殺，並確認過期與失敗回應的格式。

## 2. 在對局頁呈現說明

- [x] 2.1 [after: 1.1] 完成 Explain the best move in Traditional Chinese 與「中文說明跟隨分析結果」的頁面行為。手動驗證說明顯示在標準記法下方，白黑換手後跟著更新，翻面時文字不變，分析未完成、過期、失敗和結束時沒有舊文字，舊回應缺少欄位時仍顯示記法與評分。執行 `python manage.py test apps.chess.test_analysis` 驗證分析端點。

