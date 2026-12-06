## 1. 儲存與顯示公開名稱

- [x] 1.1 落實「公開顯示名稱獨立於私密資料」與 Local account owners can set a public display name。讓本機註冊接受選填公開名稱，驗證並儲存，空白時顯示系統代稱。以 apps/accounts/test_local_signup.py 驗證名稱去除首尾空白、拒絕電子信箱及私密名稱、留空，以及完成驗證後登入的問候。
- [x] 1.2 [after: 1.1] 依 Player name privacy 在房間列表提供本人改名入口，共用註冊的驗證規則，並在提交後更新房間列表快取版本。用 apps/chess/test_player_name_privacy.py 驗證有快取的既有帳號改名後，問候、建立者與 owner_name 皆更新，並驗證未登入提交與無效名稱皆不會更動資料。

## 2. 兩種模式的即時分析

- [x] 2.1 落實「玩家回合共用棋局分析」與 Analysis availability and authorization。讓擁有者使用有效租約分析電腦對弈的玩家回合，繼續拒絕電腦回合、非擁有者、已結束與過期局面。用 apps/chess/test_analysis.py 驗證玩家執黑或執白時的合法建議、白方視角評分、過期回應與拒絕情境皆不洩漏或誤用局面。
- [x] 2.2 [after: 2.1] 落實 Analyze the current position。在電腦對弈玩家回合顯示共用側欄，電腦回合維持自動落子，落子後分析新局面。於瀏覽器用黑白兩色驗證建議與評分更新；模擬引擎錯誤，確認分析可重試且玩家仍可手動走合法棋步。也驗證控制雙方每次黑白任一方落子後都會更新建議與白方視角評分。

## 3. 兩種模式的終局回顧

- [x] 3.1 落實「兩種模式共用終局彈窗與分析」與 Review is available after computer play 的後端資格。回顧端點及工作程序處理兩種已結束棋局，控制雙方用白方視角評估、不做關鍵步分類，電腦模式沿用玩家視角與分析指紋。用 apps/chess/test_review_views.py 和 apps/chess/test_review_worker.py 驗證兩種模式均可完成與續算，分數方向、終局陣營和關鍵步適用範圍正確，且保持非擁有者、進行中、舊資料及停用時的拒絕條件。
- [x] 3.2 [after: 3.1] 落實「依對弈模式標示走勢評分視角」、Timeline plots evaluations from the player's side 與 Only key moves receive markers and explanations。讓圖例、將殺及終局提示依模式顯示白黑陣營或玩家與電腦。用瀏覽器確認兩模式的圖例和將殺提示，折線涵蓋起始局面和每步，宣告和棋不增加折線點，控制雙方翻轉棋盤後仍以白方為正。
- [x] 3.3 [after: 2.2, 3.2] 落實兩種模式共用的終局彈窗。用 apps/chess/test_review_page.py 驗證啟用功能的已結束棋局均提供彈窗，並在瀏覽器驗證控制雙方的終局落子與和棋，以及人機的玩家終局落子、電腦終局落子與和棋。各模式均確認只自動彈出一次、正式結果保留、可關閉與重新開啟。
- [x] 3.4 [after: 3.3] 更新 README.md 的適用模式。使用依 README.md 啟動的回顧工作程序，在兩個模式驗證排隊、產生完整走勢、可重試的失敗、回訪已結束棋局與重開圖表。

- [x] 3.5 [after: 3.4] 修正終局彈窗與工作者啟動回歸。用 apps/chess/test_game_review.cjs 驗證首次在分頁直接進入終局頁時自動開啟，重新整理後維持關閉。用 apps/core/test_celery_bootstrap.py 驗證獨立 Celery 程序載入專案與 config 目錄的環境設定，並確認本機待分析對局產生完整折線。

- [x] 3.6 [after: 3.5] 讓終局頁使用與檔案內容相符的賽後回顧靜態資源版本。用 apps/chess/test_review_page.py 驗證兩種模式的腳本及樣式網址帶內容版本，並從公開測試站驗證版本網址回傳有彈窗行為的腳本及對應樣式。

實作清單調整紀錄：原本僅涵蓋電腦模式的 3.1 已由目前的 3.1–3.3 取代，原本只驗證人機回顧的 3.2 已由涵蓋兩種模式的 3.4 取代。
