## 1. 群組聊天與工作區通知

- [x] 1.1 實作「群組聊天與私人圖片」的文字送出、歷史分頁和增量讀取（Current group members exchange chat messages and images）。以 Django 測試驗證群組隔離、移除成員、重送同一訊息及分頁順序。
- [x] 1.2 [after: 1.1] 提供群組圖片驗證及私有讀取，以測試驗證檔案格式、大小上限、失敗後清理和已移除成員持舊 URL 取圖時收到 404。
- [x] 1.3 [after: 1.2] 提供桌面群組頁右側與手機版內容下方的聊天室，支援無整頁刷新取新訊息及送出失敗重試。以桌面與手機瀏覽檢查版面，並用前端測試確認增量更新及保留輸入。
- [x] 1.4 [after: 1.2] 實作「工作區聊天未讀與已讀界線」（New group chat messages appear in workspace notifications），同群組合併通知並連回聊天。以收件人測試驗證排除作者、白點刷新、移除成員、群組隔離與較舊的已讀確認保留新訊息。

## 2. 共享棋譜留言

- [x] 2.1 [after: 1.2] 實作「共享棋譜留言依單筆分享隔離」的文字留言增讀（Current members discuss each active shared game）。以 Django 測試驗證跨群組分享隔離、撤回後重發、上層撤銷和已移除成員的端點權限。
- [x] 2.2 [after: 2.1] 在共享棋譜頁顯示並送出留言，讓成員在引擎分析未完成時仍能交流。以瀏覽器檢查留言輸入與複盤控制並存，並測試留言失敗不清空草稿。

## 3. 多人試煉邀請、Email 與結算

- [x] 3.1 [after: 2.1] 在「成員開場、邀請、截止與持久排名」先擴充單題可儲存範圍並支援「個人與多人試煉的 20 分評分」（Stockfish evidence supports comparable scores and playable explanations）。測試新個人與多人場的首選滿分、評價損失、將殺、黑方視角、待評分及舊場版本分數。
- [x] 3.2 [after: 3.1] 讓當前群組成員在開場表單勾選群組成員，成功建場同時以相容的新資料結構保存固定名單和開場邀請，保留全站五題選題（Group members choose the participants of a new multiplayer trial、The server selects five positions from site-wide finished games）。測試無棋譜成員、外部帳號無權建立、非法名單、題庫不足及建場重送。
- [x] 3.3 [after: 3.2] 以固定名單和當前群組資格限制試煉清單、直接網址及作答。測試未受邀成員、移除受邀者、主持人不參賽、既有場次及個人歷史入口。
- [x] 3.4 [after: 3.3] 實作「試煉寄信與到期工作恢復」（Invited members receive trial email and an unanswered reminder）。用可控制的時鐘和郵件替身驗證開場寄信、截止前 30 分鐘寄提醒、短場、已答完、已移除、試煉刪除、送信失敗和避免重複寄送。
- [x] 3.5 [after: 3.3] 讓背景工作在截止後持久化一次排名（Multiplayer uses one fixed set and a scheduled reveal）。以時鐘和評分測試驗證截止邊界、新滿分下的部分與零作答分數、同分並列、等待評分、無人開頁和重跑。
- [x] 3.6 [after: 3.5] 在場次頁顯示截止、評分中和已結算榜單，在個人結果顯示缺答題的零分，按計分版本顯示每題與全場滿分。驗證私有歷史回應不含他人逐題作答或群組榜單，並測試個人試煉與舊場次仍正常呈現。

- [x] 3.7 [after: 3.5] 實作「群組週榜與結算郵件」的台北週界線、依場次平均排名及背景結算（Groups publish a weekly Oracle Trial leaderboard）。測試四場合計 360 分的平均為 90、週日零點、同分、未完成評分、空週、群組隔離、舊場次及重跑。
- [x] 3.8 [after: 3.7, 3.4, 1.3, 1.4] 在群組主頁底部呈現本週排名，提供結算後的固定週榜連結，並在發布後建立群組結算信。用桌面與手機檢查群組主頁，並測試通知收件人、空週、去重與群組權限。

原方案中的僅限管理員開場由 3.2 的成員開場取代。

本次修訂以版本化 20 分制取代沿用原分數上限的實作目標。新版評分、單場結算與結果呈現分別在 3.1、3.5、3.6 驗證，邀請資料持久化仍由 3.2 的建場流程交付。

## 4. 整合驗證

- [x] 4.1 [after: 2.2, 3.6, 3.8] 檢查群組聊天、未讀、棋譜留言和試煉開場、20 分制評分及每場與每週結算的整合流程。以 Spectra Verify、Django 與前端相關測試作為完成證據，並檢查資料遷移可套用且保留既有試煉資料。

## 5. 留言板頭像與放大

- [x] 5.1 [after: 2.2] 實作「留言作者頭像與放大檢視」的作者頭像與預設圖（Shared game comments show the author's avatar）。以 Django 測試當前頭像、群組與分享隔離、撤回與成員失效，並以瀏覽器或前端測試確認圖片錯誤時顯示預設圖。
- [x] 5.2 [after: 5.1] 提供共享棋譜留言板的放大及還原操作（Players can expand and restore the shared game comment board）。以前端測試驗證草稿、已載入留言、分頁、原棋步與焦點保留，並以桌面與手機瀏覽確認放大檢視及關閉控制可操作。

## 6. 通知已讀樣式與保留期限

原任務 1.4 的通知合併、白點與版本比對仍作為基礎。逐筆點擊取代先前開啟面板便整批標記已讀的行為，由 6.1 驗證。

- [x] 6.1 [after: 1.4] 實作「工作區通知逐筆已讀與五天清理」的逐筆已讀與灰色狀態（Workspace notifications show unread status、New group chat messages appear in workspace notifications）。以前端與 Django 測試確認開啟面板保持未讀、點擊只影響該筆、無連結可用鍵盤操作、新版本聊天通知保留未讀，以及已讀後仍可開啟有效連結。
- [x] 6.2 [after: 6.1] 實作五天保留與背景清理（Workspace notifications expire after five days）。以可控制時鐘及排程測試驗證到期前一刻、到期當下、已讀及未讀的刪除、合併聊天延後到期、重跑及保留關聯資料。
