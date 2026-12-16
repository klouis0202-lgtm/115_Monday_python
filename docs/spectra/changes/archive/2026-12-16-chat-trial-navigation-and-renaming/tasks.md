## 1. 群組聊天

- [x] 1.1 依「聊天頭像依目前群組資格授權」交付 Current group members can see chat author avatars 的伺服器契約，在聊天列表和送出回應加入可空站內路徑。以 Django 測試驗證現任成員可讀取、已移除作者或讀者及跨群組配對被拒，並核對回應的快取標頭。
- [x] 1.2 [after: 1.1] 在一般與放大聊天顯示作者頭像及預設棋子，並依「聊天放大保留原介面」交付 Members can expand group chat without losing their place。以用戶端測試或瀏覽器操作確認關閉按鈕、Esc、焦點、附件、草稿、捲動、歷史、增量訊息及失敗重試，並在窄螢幕核對表單可操作。

## 2. 神諭試煉

- [x] 2.1 依「試煉返回由場次歸屬決定」交付 Oracle Trials provide return links to rooms and eligible groups。以 Django 測試核對個人試煉有無歸屬房間、多人成員及已離群個人歷史的連結，並核對答題後返回再重開可見已提交的答案。

## 3. 詳情頁改名

- [x] 3.1 [after: 1.1] 依「改名沿用所有權及提交後更新快取」交付 Group administrators can rename their groups。以 Django 測試驗證管理員成功改名、一般成員的直接提交失敗、無效及重複名稱保留原值，以及原連結、代碼和不同房間擁有者下一次清單的名稱。
- [x] 3.2 [after: 3.1] 交付 Room owners can rename their available rooms。以 Django 測試驗證個人房間及群組房間擁有者可改名，其他使用者與已撤銷房間被拒，原代碼與關聯保留，預先載入的清單和名稱搜尋在成功改名後更新。

## 4. 驗證與部署

- [x] 4.1 [after: 1.2, 2.1, 3.2] 執行 Spectra Verify 和相關測試，通過後依 AGENTS.md 更新既有 Compose 部署。核對受影響服務的映像與健康狀態，並驗收聊天放大、試煉返回及改名，分別記錄驗證與部署結果。

- 驗證結果（2026-12-16） — Spectra 驗證通過，五項需求及十一個規格情境均已核對。Django 應用程式測試 412 項通過，兩項需要資料庫列鎖的測試在 SQLite 跳過。Node 用戶端測試 40 項通過。聊天另以 Chrome 驗證窄螢幕與桌面視窗的捲動、焦點及附件保留。
- 部署結果（2026-12-16） — 以既有 Compose 設定重建應用映像並重建 web、worker、beat。三個服務確認使用同一新映像，web 健康檢查通過，worker 回覆 Celery ping，beat 已送出排程工作。線上容器通過聊天資產及讀取、頭像路由、試煉返回和改名頁面的唯讀冒煙測試。
