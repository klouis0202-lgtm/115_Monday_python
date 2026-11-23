## 1. 房間列表快取

- [x] 1.1 實作 Room list responses use isolated server-side caching 與依使用者版本隔離列表快取：權限及頁碼檢查後按使用者、版本、範圍、搜尋及頁碼快取成功回應；以 API 測試驗證命中、隔離、有效期限及既有錯誤與回應格式。

## 2. 變更後失效

- [x] 2.1 [after: 1.1] 實作 Room list caches are invalidated after changes 與提交後更新快取版本：房間建立、刪除和群組刪除成功提交後更新使用者版本；以交易測試驗證搜尋、分頁、群組解除關聯及失敗回滾。
- [x] 2.2 [after: 2.1] 驗證並發舊讀取不能污染新版本，且不同使用者的快取不受影響；使用可控制交錯順序的測試，並執行相關 Django 測試。
