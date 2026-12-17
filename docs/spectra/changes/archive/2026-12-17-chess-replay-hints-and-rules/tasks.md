## 1. 共享棋譜

- [x] 1.1 實作「共享回顧使用同頁棋盤跳步」（Shared review key moves navigate the replay board）。用關鍵步索引更新共享棋盤，關閉回顧並移動焦點。驗證以 node --test apps/chess/test_game_review.cjs apps/chess/test_group_game_replay.cjs 檢查滑鼠或鍵盤啟動後顯示落子後棋盤、可前後走步、無效索引無法跳步、自己的對局複盤連結可用。
- [x] 1.2 [after: 1.1] 驗證共享跳步接到有授權的唯讀頁面。執行 python manage.py test apps.chess.test_group_shared_games apps.chess.test_game_replay，確認群組成員可讀取、他人與撤回的分享無法讀取、缺少分析仍可重播。

## 2. 人機對弈

- [x] 2.1 實作「人機對局預設隱藏即時建議」（Analyze the current position）。用按鈕切換推薦手、評價與解說，在可用的分頁儲存保存每局選擇。驗證以 node --test apps/chess/test_game_detail.cjs 檢查預設無分析呼叫、切換後分析目前局面、電腦回合可切換、選擇跨重載及按對局分開、儲存失敗時仍可切換。
- [x] 2.2 [after: 2.1] 驗證切換和回應時序。用 node --test apps/chess/test_game_detail.cjs 驗證隱藏即刻清空畫面、晚到回應或舊局面回應不會回填、開啟狀態的分析失敗可重試、完局時仍可看賽後回顧。執行 python manage.py test apps.chess.test_analysis apps.chess.test_computer_moves apps.chess.test_review_page 檢查控制雙方、純手動、人機自動走棋及賽後分析。

## 3. 公開西洋棋規則

- [x] 3.1 實作「規則頁採公開的站內章節」的入口（The homepage links to public chess rules）。提供免登入的規則路由、首頁主要操作區按鈕與回首頁連結。以 Django 測試驗證匿名首頁連結及匿名直接 GET 規則路由皆可使用，並檢查沒有登入轉址。
- [x] 3.2 [after: 3.1] 撰寫《西洋棋規則講解》的基本走棋與終局章節（The rules explain standard chess in Traditional Chinese）。提供有文字說明的棋盤圖和實例。以內容檢閱按 FIDE 第 1–5、9 條及附錄 C 核對規格列出的走棋、特殊走法、終局、和棋和記譜主題。
- [x] 3.3 [after: 3.2] 完成正式競賽章節、附錄參照及整頁目錄。以內容檢閱按 FIDE 第 4、6–12 條、附錄及指引核對競賽情境，再以手機檢視和鍵盤驗證首頁入口、目錄跳轉、棋盤圖文字及返回首頁。

## Apply 後的驗證及部署

完成上述實作任務後，依 AGENTS.md 跑 Spectra Verify 與相關測試。通過且建置內容在授權範圍內時，更新既有 Compose 部署。以服務及映像狀態、網頁健康檢查和受影響服務的健康結果驗證部署，並冒煙測試共享跳步、人機建議切換與匿名規則頁。
