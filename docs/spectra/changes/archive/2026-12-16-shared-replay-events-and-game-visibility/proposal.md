## Why

群組成員瀏覽共享棋譜時，需要逐步操作才能找到吃子、將軍等事件。玩家也需要從房間移除不再想保留於介面上的棋局，避免它繼續出現在搜尋和群組分享中，同時保留後端棋譜。玩家也需要按日期找到對局和神諭試煉，並在開啟前辨識時間。

## What Changes

- 在群組共享棋譜顯示與自己的複盤相同的棋步事件。點擊事件後，在同頁顯示該手落子完成後的局面。
- 在房間的對局清單提供「刪除棋局」，由棋局擁有者確認單筆操作。刪除後，該局從房間清單、名稱與代碼搜尋結果及所有群組的共享棋譜清單消失，舊連結與直接請求也失效。
- 保留原始棋局、棋譜、賽果與已保存的分析，透過後端存取狀態撤銷使用者權限。

- 各對局模式與神諭試煉列表可依日期搜尋，並在開啟前呈現紀錄日期時間。
- 試煉建立者確認後可永久刪除該場及其題目與作答。
- 刪除房間撤銷房間及其內容的使用者存取，保留後端資料。

## Capabilities

### New Capabilities

- `game-visibility`: 擁有者刪除單局後，撤銷使用者從清單、搜尋與直接請求存取該局的權限，並保留棋局資料。

### Modified Capabilities

- `group-shared-games`: 共享棋譜可點選棋步事件，來源棋局或房間被擁有者刪除時，各群組的分享存取一併失效，並可依棋局日期搜尋。
- `room-group-deletion` 採房間撤銷存取，保留房間及內容。
- `blind-chess-challenges` 加入試煉日期篩選、列表建立時間及建立者永久刪除。

## Impact

- 棋局存取狀態與遷移涉及 apps/chess/models.py 與 apps/chess/migrations/。
- 私人清單、搜尋、複盤、對局及分析驗權涉及 apps/chess/views.py、apps/chess/urls.py、apps/chess/gameplay.py、apps/chess/replay_views.py 與 apps/chess/review_views.py。
- 共享棋譜的驗權及呈現涉及 apps/chess/group_share_views.py 和 apps/chess/templates/chess/group_game_replay.html。試煉與房間使用者入口涉及 apps/chess/challenge_views.py 及對應列表模板。房間的刪除入口位於 apps/chess/templates/chess/room_detail.html。
