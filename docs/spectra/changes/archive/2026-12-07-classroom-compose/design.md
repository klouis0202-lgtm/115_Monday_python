## Context

`Dockerfile` 供單容器教學使用。正式設定位於 `config/settings/prod.py`，R2 上傳與 Redis 連線已有設定入口。使用者指定以工作區的 `db.sqlite3` 匯入，且本機目前有預覽容器與 cloudflared 程序，須確認其公開路由後才能切換。

## Goals / Non-Goals

**Goals:** 範圍包含本機六項服務的 Compose 部署、既有 SQLite 紀錄匯入、網站與 worker 共用私有檔案空間、固定網域及啟停與驗收文件。

**Non-Goals:** 範圍外包含改版單容器教學、遷移 R2 bucket、重整既有 OAuth 或電子郵件流程，CSV 匯出與下載功能，以及自動切換正在使用的 Cloudflare 路由。

## Decisions

### 獨立 Compose 專案與憑證設定

用獨立的 Compose 專案名稱和內部網路，資料庫與 Redis 均不發佈主機埠。重用現有 app 映像的依賴與 Stockfish，為 Compose 指定正式命令，讓教學映像保留原有入口。建立 Git 忽略的 `.env.compose`，讀取現有可沿用值與生成缺少值的流程需可重跑且保留原檔，遇到資料卷已存在但帳密缺失或不一致時立即停止。以同一組 PostgreSQL 參數衍生正確編碼的 DATABASE_URL，並讓 Tunnel token 只傳給 cloudflared。共用既有 `.env` 直接覆寫值會影響其他流程，因此部署設定使用獨立檔案。

### 網站健康與公開路由

PostgreSQL 透過實際認證查詢、Redis 透過認證 PING 判定就緒。Web 啟動鏈執行 migrate 和 collectstatic，再由 exec 啟動 Gunicorn，避免獨立的一次性初始化在後續網站啟動時被跳過。網站就緒端點回傳 HTTP 200 或 503，驗證資料庫與快取可用並避免曝露內部錯誤；本機容器健康檢查不依賴 Cloudflare。Worker、固定單一實例的 Beat 和 Tunnel 都依賴網站健康。Beat 使用專案的 Django 資料庫排程套件。Compose 的依賴條件用於首次啟動與重新建立時的檢查，已運行的相依服務需先停止，再重啟網站以重驗順序。

### 使用者指定公開主機

**Supersedes**: classroom-compose / 網站健康與公開路由（固定公開主機的部分）

以 `CLASSROOM_PUBLIC_HOST` 接收使用者指定的完整主機名稱。未確認公開主機時，Django 使用本機驗收的主機。依使用者指示可啟動既有 token 的 connector，從它取得 Cloudflare 後台已發佈的路由，再確認正確主機與來源。Cloudflare 後台的 Published application 將已確認的主機名稱指向 `http://web:8000`，由容器網路解析來源。Django 使用該主機名及其 HTTPS CSRF 來源，保留 HTTPS 轉址與安全 Cookie，只讓可信代理的 X-Forwarded-Proto 決定公開請求的協定。檢查現行 connector 和路由，若切換會影響正在服務的來源，先確認切換時機。內部驗收可先在未啟動 Tunnel 的情況完成。

### 一次性 SQLite 匯入與 Site 核對

先以唯讀方式盤點 `db.sqlite3` 的完整性、遷移狀態與紀錄。確認正確的 PostgreSQL 目標、資料版本和基線並產生可讀取的目標備份，資料寫入前隔離網站、worker 和 Beat。以 Django 模型及關聯為匯入範圍，盤點遷移生成的 Site、權限、ContentTypes 與種子資料，按自然鍵對應以避免衝突。保留應用紀錄的識別與關聯，重設 PostgreSQL 序列。匯入須有交易邊界，碰到既有業務資料、不可解的衝突或未預期的排程就先釐清。用可重複執行的預檢及一次性操作取代每次網站啟動都重匯，保留來源與目標備份。匯入後核對 Django Site、Google 應用程式與 Site 的關聯，紀錄及處理欠缺或衝突的設定，驗證 Email/密碼登入頁在 OAuth 未備妥時回應成功。

### 私有檔案共用 volume

**Supersedes**: classroom-compose / 私有棋局 CSV 的 worker 與網站共用儲存

網站與 worker 掛載同一份可寫入的私有命名 volume，路徑位於 static、media 與 R2 之外。驗收以 worker 寫入無敏感資料的檔案、網站讀回並清理，並確認一般 down 後資料仍在。


## Implementation Contract

- 首次啟用先啟動 PostgreSQL、Redis 並完成匯入，核對排程和來源設定後才開放網站。一般啟動只跑與網站啟動有關的初始化。資料庫、備份、R2 憑證和 Tunnel token 的驗收均只記錄狀態及缺少的變數名。
- PostgreSQL 和 Redis 未健康時網站不啟動。任一初始化指令失敗時網站以失敗狀態結束，Gunicorn 和依賴網站的服務不開始。兩種失敗各用隔離的驗證專案測試，檢查容器狀態與啟動紀錄。
- 操作文件列出首次環境設定、匯入、啟動、狀態、停止及檔案盤點方式。用一般 down 和重新 up 驗證 PostgreSQL 紀錄及私有 volume 保留，文件說明 down -v 會刪除相關 volume，並分別標示 OAuth 完整登入、R2 上傳與公開 HTTPS 的實測或未測結果。

## Risks / Trade-offs

- 既有 Tunnel connector 可能服務同一公開網域。先從目前路由及 connector 狀態確認切換影響。
- 匯入的模型欄位可能只記錄圖片或檔名。盤點 R2 物件、舊本機檔與 CSV 狀態，持久化空間和資料庫各自驗收。
- SQLite 遷移版本或資料約束可能與 PostgreSQL 不符。來源有待套用遷移時先在副本上處理，並核對結果；目標有珍貴資料或無法安全對應時中止。

## Migration Plan

1. 盤點來源、目標、既有設定與公開路由。保留原始 SQLite、既有密碼與現有預覽。
2. 啟動資料庫與 Redis，驗證目標身分，建立 PostgreSQL 備份後才執行目標遷移和匯入。依涵蓋模型核對筆數、關聯與新增紀錄的序列。
3. 核對 Django Site、OAuth 與現存排程，先執行內部驗收，再按確認的路由切換時機啟動 Tunnel 和驗證 HTTPS。
4. 匯入失敗以交易回復並重查目標。需要從備份還原既有資料庫時，先確認目標與授權。停止 Compose 使用一般 down；啟用曾有連線的舊 Cloudflare 路由前先確認其來源可用。

## Open Questions

- 使用者的新公開主機名稱、是否需要安排切換時機，留待首次部署前查證。
- 來源資料的實際遷移版本、排程、Google 應用程式與實體檔案對應，留待執行唯讀盤點確認。
