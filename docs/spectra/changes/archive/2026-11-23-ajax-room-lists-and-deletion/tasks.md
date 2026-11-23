## 1. 後端擴充

- [x] 1.1 實作「後端分頁及 AJAX 列表」及 Room lists support server-side pagination：新增本人及群組房間 JSON，驗證搜尋、穩定排序、頁碼邊界、總數、401 與群組隔離；執行 Django 測試。
- [x] 1.2 [after: 1.1] 實作「刪除對象與確認」所需的刪除端點及 Deletion enforces ownership and safe methods；測試 CSRF、POST、跨使用者隔離、刪房間連帶刪對局及刪群組保留房間。

## 2. 頁面轉換

- [x] 2.1 [after: 1.2] 轉換我的房間頁的 AJAX 搜尋與分頁及「等待及失敗呈現」，符合 List loading states are understandable；測試載入、空結果、失敗重試、登入過期、網址與舊請求順序。
- [x] 2.2 [after: 2.1] 轉換群組內房間列表為 AJAX 分頁並沿用等待及失敗呈現；測試群組隔離、頁碼、空結果、失敗重試及瀏覽器前後頁。
- [x] 2.3 [after: 2.2] 實作 Users can select and confirm deletion：在兩處建立房間按鈕旁放置單一對象選擇與白底、滑入紅底的刪除入口；測試取消、確認文字、成功刷新、目前群組刪除後導向與失敗提示，手動檢查鍵盤及視覺狀態。

## 3. 完成驗證

- [x] 3.1 [after: 2.3] 移除兩處舊的整頁清單資料載入，保留頁面框架，核對 Future list data is fetched asynchronously 規格記錄涵蓋未來新增或改寫列表；執行 Django 測試並手動檢查兩頁。

## 4. 每頁房間數調整

- [x] 4.1 [after: 3.1] 將我的房間與群組內房間每頁數量由 10 改為 5，更新分頁資訊並以 Django 測試驗證首末頁、搜尋及兩處列表。

