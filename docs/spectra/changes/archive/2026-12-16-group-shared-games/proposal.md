## Why

群組成員目前只能透過「我的房間」開啟自己的對局，缺少一起檢視完局棋譜和賽後分析的地方。由玩家選擇要分享的對局和群組，讓成員能一起回顧，同時保有各自房間的隱私。

## What Changes

- 玩家可從自己已結束的對局選擇已加入或管理的群組。相同對局可分別分享至不同群組，每個群組只顯示一筆，可分別撤回。
- 群組詳情提供「共享棋譜」入口。群組管理員與已批准成員可逐步重播該局、查看結果，以及已儲存的賽後分析。分析尚未完成或無法取得時，頁面仍可重播棋譜。
- 分享者可撤回。群組清單、重播與分析請求都核對目前的成員資格和分享狀態。原對局與其他房間資料維持既有權限。

## Capabilities

### New Capabilities

- `group-shared-games` 提供群組內的單局分享、唯讀重播和撤回。

### Modified Capabilities

- `post-game-computer-review` 允許符合資格的群組成員經由有效分享讀取既有賽後分析，維持原對局的分析權限與排程入口。

## Impact

- 擴充 apps/chess/models.py 和 apps/chess/migrations/ 的分享資料，透過 apps/chess/group_membership.py 配合成員移除。
- 擴充 apps/chess/urls.py、apps/chess/views.py 和 apps/chess/review_views.py，增加群組內的分享、撤回及唯讀查詢。
- 擴充 apps/chess/templates/chess/game_detail.html、apps/chess/templates/chess/group_detail.html 及共用回顧呈現，加入共享重播頁。
- 沿用現有棋譜重建、分析資料與背景工作。驗收測試覆蓋群組資格、授權失效、重播順序和分析讀取。
