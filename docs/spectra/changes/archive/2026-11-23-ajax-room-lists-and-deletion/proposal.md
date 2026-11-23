## Why

房間列表目前整頁載入且沒有分頁，資料增加時操作與等待體驗欠佳；使用者也缺少刪除房間和群組的操作。需要建立未來列表資料載入的共同規則。

## What Changes

- 我的房間及群組內房間列表改由 AJAX 載入並由後端分頁，提供等待、空結果、錯誤與重試狀態。
- 記錄未來新增或改寫的列表應以 AJAX 取得資料的共同要求。
- 在建立房間操作旁提供刪除房間、刪除群組的入口，刪除前顯示一次確認與影響；按鈕白底，滑鼠移入時紅底。
- 保護資料歸屬並明確說明刪除影響。

## Capabilities

### New Capabilities

- `ajax-list-data`: 列表資料非同步載入的共同要求及兩處房間列表的分頁和狀態。
- `room-group-deletion`: 房間與群組的刪除入口、確認及資料歸屬限制。

### Modified Capabilities

無。

## Impact

- `apps/chess/views.py`、`apps/chess/urls.py`：列表資料和刪除端點。
- `apps/chess/templates/chess/room_list.html`、`apps/chess/templates/chess/group_detail.html` 與棋局靜態資產：列表互動與刪除入口。
- `apps/chess/tests.py`：涵蓋權限、分頁、刪除與狀態。
