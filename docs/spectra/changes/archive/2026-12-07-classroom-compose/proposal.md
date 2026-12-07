## Why

課堂需要展示由 PostgreSQL、Redis、Django、Celery 與 Cloudflare Tunnel 組成的環境，並沿用現有 SQLite 的資料和單容器教學流程。部署者需要能在啟動失敗時辨認原因，並在重啟後取回資料與私有匯出檔。

## What Changes

- 新增根目錄的 `compose.yml` 和首次部署文件。網站採正式設定與 Gunicorn，通過相依服務健康檢查後執行資料庫遷移及靜態檔案收集，網站就緒後才啟動 worker、單一 Beat 和 Tunnel。
- 延用現有 R2、Resend 與 Tunnel 設定。僅在初次建立時產生缺少的 Django、PostgreSQL 與 Redis 密碼，並將真實憑證放在 Git 忽略的環境變數檔。
- 提供從既有 `db.sqlite3` 匯入 PostgreSQL 的操作。先檢查來源與目標、備份目標，再驗證匯入結果和 Django Site、Google OAuth、一般登入頁。
- 網站與 worker 掛載同一份私有命名 volume，供檔案儲存。
- 記錄使用者指定網域的 Cloudflare 路由、HTTPS 代理設定、資料保留行為、啟停指令和實測結果。

## Capabilities

### New Capabilities

- `classroom-compose` — 課堂部署、資料匯入、服務啟動條件與 HTTPS 存取。

### Modified Capabilities

## Impact

- 影響 `compose.yml`、`.gitignore`、環境設定工具、Django 的部署設定、健康檢查路由與操作文件。
- 需確認本機 Docker 專案、既有預覽服務、PostgreSQL 目標資料、`db.sqlite3` 與 Cloudflare 路由的狀態。
