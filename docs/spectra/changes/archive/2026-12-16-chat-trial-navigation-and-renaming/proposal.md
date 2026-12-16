## Why

群組聊天缺少共享棋譜留言板已有的放大檢視與作者頭像。神諭試煉缺少一致的房間返回入口，群組管理員與房間擁有者也需要在原頁面更正名稱。

## What Changes

- 群組聊天提供放大檢視，在訊息作者旁顯示具群組存取保護的頭像。
- 個人及多人試煉提供「我的房間」。有房間的個人試煉提供「回到房間」，多人試煉向仍有群組資格的使用者提供「回到群組」。
- 群組管理員和房間擁有者可在各自的詳情頁修改名稱。成功儲存後，詳情和相關清單顯示新名稱，原代碼及連結繼續有效。

## Capabilities

### New Capabilities

### Modified Capabilities

- `group-chat` — 既有聊天加入放大檢視及作者頭像。
- `blind-chess-challenges` — 試煉依場次歸屬及現有權限提供返回目的地。
- `group-membership` — 群組管理員可更改群組名稱。
- `analysis-room-creation` — 房間擁有者可更改已建立的房間名稱。

## Impact

- 群組聊天涉及 apps/chess/group_chat.py、群組聊天樣板、靜態資產及 apps/chess/urls.py。
- 試煉導覽涉及 apps/chess/challenge_views.py 及試煉頁樣板。
- 改名涉及 apps/chess/views.py、apps/chess/forms.py、詳情頁樣板、apps/chess/urls.py 及 apps/chess/room_cache.py。沿用現有名稱欄位與識別碼。
