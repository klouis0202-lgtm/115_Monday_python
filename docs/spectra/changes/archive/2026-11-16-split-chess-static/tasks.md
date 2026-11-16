## 1. 靜態資源

- [x] 1.1 建立 app 範圍的靜態資源：將深色主題和對局 CSS、棋盤 JS 複製到 chess 的 static 目錄，保持原內容；以內容比對確認與原模板一致。
- [x] 1.2 [after: 1.1] 實作 Chess pages load their static assets：切換共用深色及對局模板到 Django static 引用，保留 meta、palette 和 CSS 順序並移除已搬移的內嵌內容；以 findstatic 及模板內容檢查確認資源可找到且不重複載入。

## 2. 行為驗證

- [x] 2.1 [after: 1.2] 驗證保留模板資料與棋盤互動及 Board interaction remains available：執行 Django chess 測試，並在有效棋盤測試選取、方向鍵、翻轉及玩家標籤；在錯誤棋盤和停用 JavaScript 時確認錯誤或提示可見。
- [x] 2.2 [after: 1.2] 檢查房間、群組和對局頁面桌面及窄螢幕的樣式與拆分前一致，確認 palette 覆蓋順序及靜態資源載入正常。
