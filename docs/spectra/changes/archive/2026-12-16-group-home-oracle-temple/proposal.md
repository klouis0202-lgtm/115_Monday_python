## Summary

將 ChessOracle 群組主頁重整為「神諭棋殿」風格。沿用首頁的深紫底色、字體層級及細描邊，讓群組資訊、主要操作、棋譜與聊天更容易找到。

## Motivation

群組主頁寬版已有右側聊天和底部週榜，但主欄先呈現成員與管理資訊，共享棋譜只在頁首提供連結。窄版聊天接在長內容之後，週榜也有獨立橫向捲動容器。用緊湊頁首、清楚的內容順序和可換行的元件改善找路與閱讀，並用局部光效建立棋站識別。

## Proposed Solution

- 將群組名稱、摘要、建立房間與多人神諭試煉放在頁首。桌面左側顯示共享棋譜和既有房間，右側顯示群組聊天，週榜橫跨下方。
- 手機單欄呈現，頁首提供聊天與棋譜捷徑。棋譜列、對話、圖片及週榜可隨欄寬換行。現有聊天放大、房間搜尋與分頁、群組管理及通知跳轉繼續可用。
- 共享棋譜區從現有群組共享棋譜頁取得最近的有效分享，提供通往既有棋譜頁的連結。完整清單連結常駐，涵蓋空清單與讀取失敗。
- 頁首使用局部藍紫光霧、騎士剪影及淡棋盤紋。金色邊光集中於主要操作和選中狀態，小羽翼標示試煉入口，第一名以王冠及靜態光環標示。

## Impact

- Affected specs: group-home-presentation
- Affected code:
  - Modified: apps/chess/templates/chess/group_detail.html, apps/chess/templates/chess/group_shared_games.html, apps/chess/templates/chess/partials/weekly_oracle_board.html, apps/chess/static/chess/css/group_chat.css
  - New: apps/chess/static/chess/css/group_home.css, apps/chess/static/chess/js/group_home.js
