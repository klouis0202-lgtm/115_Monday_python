## 1. 建立共用元件

- [x] 1.1 建立 Core 擁有共用導覽 的品牌、導覽模板及 CSS，先與現有實作並存；以模板渲染及 findstatic 測試確認品牌與樣式可用，並執行現有相關測試。
- [x] 1.2 [after: 1.1] 建立 基礎模板提供擴充區塊，讓 Shared page layouts preserve content and extensions 的標題、head、導覽、內容和 body 擴充可由子模板提供；以模板渲染測試確認區塊輸出並執行現有相關測試。

## 2. 遷移頁面

- [x] 2.1 [after: 1.2] 遷移房間與群組頁至共用佈局，實現 Shared navigation preserves page destinations 和 Shared page layouts preserve content and extensions：以渲染測試確認房間／群組連結、aria-current、標題、內容和頁尾，並執行 chess 測試。
- [x] 2.2 [after: 2.1] 遷移 allauth 佈局至共用導覽，保留登入狀態連結、原有區塊與訊息；以匿名及登入渲染測試、區塊延伸測試及帳號相關測試確認。
- [x] 2.3 [after: 2.2] 遷移首頁、登入和對局頁的可共用品牌／導覽結構，保留首頁錨點、返回首頁與返回所屬房間；以各頁渲染測試和棋盤測試確認目的地與內容。
- [x] 2.4 [after: 2.3] 移除已無引用的舊導覽片段及重複導覽 CSS，保留其餘主題與樣式順序；以引用搜尋、findstatic 和 core、chess、帳號測試確認沒有遺失資源或模板。

## 3. 完整檢查

- [x] 3.1 [after: 2.4] 在桌面與窄螢幕檢查首頁、登入、房間、群組、帳號佈局及對局頁導覽與原外觀一致，並手動驗證導覽、登入狀態和棋盤互動；記錄實際檢查結果。
