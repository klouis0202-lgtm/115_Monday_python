## 1. 落子回應

- [x] 1.1 共用落子回應標記將軍與將死。讓 save_move 回傳提示類型與棋色。用 Django 落子端點測試驗證玩家與電腦的將軍、將死、普通落子及和棋回應，也驗證失敗的落子不會觸發提示。

## 2. 棋盤提示與回顧

- [x] 2.1 [after: 1.1] 棋盤更新後顯示提示，再銜接自動回顧。實作 Check and checkmate notifications during two-sided play 與 Check and checkmate notifications during computer play。在瀏覽器驗證兩種模式都顯示正確棋色，提示在頁面持續開啟時顯示 2 秒後關閉，期間可以合法應手，重整後無重播。
- [x] 2.2 [after: 2.1] 實作 Review is available after computer play 的將死順序。用瀏覽器或回顧腳本測試驗證兩種模式的回顧都在將死提示關閉後自動開啟，和棋及首次開啟已結束棋局仍依原條件開啟回顧。
