## Summary

為房間列表 AJAX API 加入後端快取，並在房間或所屬群組資料變更後使相關快取失效。

## Motivation

目前每次列表請求均重新查詢資料庫；重複查詢可重用結果，同時必須保留使用者隔離與列表資料的新鮮度。

## Proposed Solution

- 沿用既有 Redis 快取及有效期限，依使用者、群組、搜尋條件與頁碼區分結果。
- 成功建立、刪除房間及刪除群組後，使該使用者相關列表快取失效。
- 維持現有權限檢查、回應格式、搜尋及分頁行為。

## Impact

- Affected specs: ajax-list-data
- Affected code:
  - Modified: apps/chess/views.py, apps/chess/tests.py
  - New: 視實作需要新增房間列表快取輔助程式。
  - Removed: none
