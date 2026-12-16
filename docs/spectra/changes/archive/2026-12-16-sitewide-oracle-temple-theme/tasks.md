## 1. 共用主題與入口

- [x] 1.1 建立共用主題與版型啟用方式，採用設計的局部光源與可讀性規則，讓啟用頁可呈現深紫面板、紫色光霧、金色重點及清楚焦點。以瀏覽器確認光暈可穿透點擊，並確認首頁及登入的 HTML 沒有啟用主題。對應 Oracle Temple product theme coverage。

## 2. 逐批套用

- [x] 2.1 [after: 1.1] 讓工作台、問候頁、群組與房間清單、房間詳細及相關操作表單呈現共用主題。開啟代表頁面，檢查導覽、空清單和表單送出按鈕，並在窄版確認長名稱能換行。
- [x] 2.2 [after: 1.1] 讓群組主畫面、共享棋譜清單及週榜呈現一致的主題並保留群組專有的光效。以瀏覽器操作聊天捷徑和共享棋譜連結，查驗並列第一、空榜與表格局部捲動。
- [x] 2.3 [after: 1.1] 套用對局、複盤及共享棋譜複盤的響應式版型與棋盤規則。以 320 px 瀏覽器走子、步進棋譜和開啟分析，確認棋盤完整、比例為正方形且控制項可操作。
- [x] 2.4 [after: 1.1] 套用試煉列表、作答、結果與管理畫面的主題。逐一載入代表畫面並在窄版完成一次作答，確認答案、回饋及下一步操作可讀與可用。
- [x] 2.5 [after: 2.1] 讓註冊、驗證、登出、個人資料、密碼重設及第三方驗證錯誤等帳號畫面呈現新主題。檢視帳號畫面並在窄版觸發驗證錯誤，確認提示、欄位及送出按鈕可閱讀及操作。比對登入畫面仍使用原有樣式。

## 3. 整合與驗收

- [x] 3.1 [after: 2.1, 2.2, 2.3, 2.4, 2.5] 清理已被共用主題取代且沒有其他使用者的規則，驗證所有納入版型仍可載入正確靜態檔案。檢查模板資源引用，並開啟首頁、登入及各版型代表頁確認樣式載入。
- [x] 3.2 [after: 3.1] 按 Usable layouts across viewport widths 驗收 320、390、768、1440 px 的代表畫面與長文字、驗證錯誤、空狀態和寬表格。記錄根頁面無橫向捲動、控制項不重疊、鍵盤焦點清楚及棋盤完整的結果，並比對改版前後的首頁及登入畫面。
- 瀏覽器驗收使用獨立 SQLite 預覽與 Chrome。20 個代表畫面通過四種寬度的主題載入與整頁寬度檢查。另驗證棋盤與棋格為正方形、實際走子、複盤步進、試煉答題、鍵盤焦點、錯誤提示、空清單、刪除視窗取消及表格局部捲動。首頁及登入頁於四個寬度的改版前後截圖逐像素一致。
- spectra-exclude: oracle-temple-site-theme / A player moves between product areas | 主題由版型固定選用，既有導覽和操作由原測試保護，固定呈現以跨頁瀏覽器驗收確認。
- spectra-exclude: oracle-temple-site-theme / A visitor opens an excluded entry screen | 入口版型固定呈現，透過瀏覽器比較改版前後截圖。
- spectra-exclude: oracle-temple-site-theme / A player uses chess controls on a narrow screen | 走子及複盤原有互動有測試，棋盤尺寸及控制項位置是版型的視覺屬性，透過窄版瀏覽器操作確認。
- spectra-exclude: oracle-temple-site-theme / A long name or an error appears on a narrow screen | 固定換行樣式由瀏覽器以長名稱與真實表單驗證錯誤確認。
- spectra-exclude: oracle-temple-site-theme / A player uses keyboard navigation | 焦點輪廓為固定 CSS，透過瀏覽器鍵盤操作檢查實際輪廓。
- spectra-exclude: oracle-temple-site-theme / A player reads a wide table on a narrow screen | 表格捲動範圍為固定 CSS，透過超出容器的表格測試資料確認。
- [x] 3.3 [after: 3.2] 執行 Spectra Verify 及相關測試，記錄群組、棋局、試煉和帳號流程檢查結果。依 AGENTS.md 於驗證通過且建置範圍合規後更新 Docker，確認受影響服務使用新映像、網頁健康檢查及適用的服務檢查通過，並對主題頁做快速檢查。
- 規格驗證確認兩項需求均有實作，六個視覺情境都有瀏覽器驗收紀錄。Django 工作台、棋局與帳號等測試共執行 421 項，419 項通過，2 項因 SQLite 不具備測試所需功能而跳過。
- 使用既有 Compose 設定與環境檔重建 web、worker、beat，確認三者共用同一個新映像。網頁健康端點回傳 200，worker 回應 ping，beat 的 DatabaseScheduler 已啟動。部署後確認主題頁可下載加上雜湊的樣式表，首頁與登入頁未載入主題。

