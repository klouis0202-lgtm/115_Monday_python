## 1. 白方與黑方的關鍵步判定

- [x] 1.1 從落子方比較實戰與替代走法，依同一套規則判定白方與黑方的重大失誤、把握機會和關鍵防守，並以棋色呈現分數與將殺解說。補充 apps/chess/test_review_moments.py 的對稱案例，涵蓋兩色的分類、將殺方向與分數缺口，並驗證電腦對弈的分類維持原有行為。
- [x] 1.2 [after: 1.1] 在玩家控制雙方的分析工作中產生關鍵步，沿用比較預算與檢查點。用 apps/chess/test_review_worker.py 驗證白方基準的點位、實戰將殺或由落子造成的和棋、無新增落子的宣告和棋，以及引擎中斷後沿用進度。

## 2. 既有棋局補算

- [x] 2.1 [after: 1.2] 舊分析按需補算（Existing control-both-sides reviews gain key moves on demand）。加入預設未完成的關鍵步完成欄位及資料庫遷移，由有效工作在完成時一併保存清單和完成標記。開啟相同棋譜與引擎設定的舊分析時保留點位，沿用排隊機制取得一次有效工作。以 apps/chess/test_review_store.py、apps/chess/test_review_views.py 和 apps/chess/test_review_worker.py 驗證舊資料補算、並行請求及過期工作寫入、完成空清單的重開行為、與電腦對弈及權限的回歸。

## 3. 賽後視窗

- [x] 3.1 共用關鍵步清單與標記（Only key moves receive markers and explanations）。雙方模式的賽後視窗顯示依棋譜順序排列的關鍵步，標記連到同一筆清單項目，折線仍以白方為基準，完成但沒有關鍵步時顯示空清單提示。用 apps/chess/test_review_page.py 驗證兩種模式都渲染清單，並在 apps/chess/test_game_review.cjs 驗證標記連結、白方與黑方的項目和完成前後的空清單提示。
- [x] 3.2 [after: 2.1, 3.1] 驗證舊雙方模式棋局從開啟視窗到顯示補算結果的流程。確認已有折線在排隊及處理期間可見，分析完成後清單與標記會更新。執行 `python manage.py test apps.chess` 與 `node --test apps/chess/test_game_review.cjs`，並核對賽後視窗收到各狀態時的畫面。

