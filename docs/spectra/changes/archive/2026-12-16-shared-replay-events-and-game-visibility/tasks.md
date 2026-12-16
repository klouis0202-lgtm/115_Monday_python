## 1. 單局刪除與存取

- [x] 1.1 建立「單局刪除與使用者存取」的房間及棋局的可空撤銷時間及共用可見查詢。驗證遷移保留既有棋局的可見性，內部查詢仍取得標為撤銷的列。
- [x] 1.2 [after: 1.1] 落實 Deleted games are absent from player discovery and direct access 的房間查詢規則，讓一般清單、名稱及代碼搜尋、建立棋局失敗的房間頁都排除撤銷棋局。以 Django 整合測試驗證完整與部分字串，以及搜尋結果仍包含符合的其他棋局。
- [x] 1.3 [after: 1.1] 保護私人詳情、複盤、落子、宣告和棋、引擎與賽後分析，撤銷後的請求回 404。對競態下的玩家寫入，在現有交易或條件更新中重驗狀態。以 Django 端點回歸測試驗證直接請求、延後寫入、未啟動新分析及已授權未撤銷棋局的正常路徑。
- [x] 1.4 [after: 1.2, 1.3, 2.1] 落實 Owners can delete individual games from player access，在房間單局清單加入確認及受 CSRF 保護的擁有者 POST。以 Django 整合測試驗證三種棋局狀態、擁有者和非擁有者、重試、回房間及資料保留；在房間頁確認取消不送出請求。

## 2. 群組共享棋譜

- [x] 2.1 [after: 1.1, 1.3] 落實「群組分享連結失效」與 Game deletion revokes access through all group shares。將撤銷狀態納入共享查詢，並在既有鎖定流程內阻止為撤銷棋局建立分享。以 Django 整合測試驗證同局在兩個群組的列表、棋譜及分析舊連結一併失效，其他分享仍可讀取。
- [x] 2.2 [after: 2.1] 落實「共享棋步事件」與 Shared replay supports navigation by recorded move event。從有效棋譜產生事件並接上共用的棋盤切換。以 Django 分享頁測試驗證事件索引和標籤、缺少引擎分析、無事件及無效歷史；執行 node --test apps/chess/test_group_game_replay.cjs 驗證點擊後棋盤與目前事件同步。

## 3. 房間刪除、日期與試煉

- [x] 3.1 [after: 1.4, 2.2] 落實「房間刪除保留後端資料」與 Users can select and confirm deletion。驗證房間列表快取刷新、房間與棋局和試煉資料保留、舊房間及其內容的入口失效，並驗證群組刪除及範圍規則。
- [x] 3.2 [after: 3.1] 落實「日期搜尋與進入前顯示」及 Game lists filter by date and show timestamps、Shared game lists filter by game date、Oracle Trial lists filter by creation date and show timestamps。以整合測試驗證各模式、名稱與日期交集、共享棋譜和試煉的台北跨日篩選及列表時間。
- [x] 3.3 [after: 3.2] 落實「試煉由建立者永久刪除」及 Oracle Trial hosts can permanently delete their trials。以整合測試驗證確認、CSRF、建立者和非建立者、刪除題目與作答以及舊入口失效。

## 4. 整體驗證

- [x] 4.1 [after: 3.3] 驗證「保留匿名盲棋的資料邊界」，確認內部選題仍可使用保留的完局，公開題目資料沒有來源棋局識別或連結。執行相關 Django 回歸及棋盤測試，並以 Spectra Verify 逐項對照刪除、搜尋、直接請求和棋步跳轉。
