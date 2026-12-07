# 課堂用 Django Compose

展示網址為 <https://test1.chessoracle-plus-stockfish.date/>。PostgreSQL、Redis、Django、Celery worker、單一 Celery Beat 和 Cloudflare Tunnel 由 `compose.yml` 管理。Django、PostgreSQL 和 Redis 均未對主機發佈容器埠。既有 Dockerfile 的單容器教學入口仍可使用。

## 首次設定與 SQLite 匯入

從專案根目錄執行，並先啟動 Docker Desktop。

```powershell
uv sync --locked
uv run --locked python scripts/setup_compose.py
docker compose --env-file .env.compose config --quiet
docker compose --env-file .env.compose build web
docker compose --env-file .env.compose up -d --wait postgres redis
uv run --locked python scripts/classroom_import.py preflight
uv run --locked python scripts/classroom_import.py import
```

- 設定工具沿用 `.env` 中的 Tunnel、R2、Resend 和既有憑證，將缺少的 Django 金鑰及 PostgreSQL、Redis 密碼補到 Git 忽略的 `.env.compose`。重跑會保留已填值。部署設定若缺漏或 `DATABASE_URL` 不一致，請依報出的欄位名稱核對原設定。檢查 Compose 時保留 `config --quiet`，避免印出展開後的環境變數。
- `preflight` 唯讀列出 SQLite 資料表筆數、已套用的遷移與 PostgreSQL 目標狀態。`import` 會再檢查目標，在 `.classroom-data/backups/` 建立並讀取驗證 PostgreSQL 備份，然後用 SQLite 快照匯入。匯入會核對 Django 紀錄、資料表筆數和關聯。實際來源 `db.sqlite3` 保留原檔。
- 第一次匯入前只啟動 PostgreSQL 與 Redis。若目標已有應用資料，匯入會停止。不要清除 volume 以繞過這項檢查。已匯入的目標平時直接啟動，同一個 SQLite 快照再次執行匯入時會回報已完成。

## Cloudflare 路由與網站啟動

1. 在 Cloudflare Dashboard 開啟 **Networking → Tunnels**，選擇 `.env` 中既有 token 對應的 Tunnel。
2. 在 **Routes → Published application** 核對公開主機是 `test1.chessoracle-plus-stockfish.date`，服務類型為 **HTTP**，來源為 `http://web:8000`。`web` 是 Compose 網路上的 Django 服務名稱。這次實測所用的路由已存在。 [Cloudflare 路由設定](https://developers.cloudflare.com/tunnel/get-started/)
3. 在 `.env.compose` 將 `CLASSROOM_PUBLIC_HOST` 設為該公開主機名稱（只有主機名）。Django 會以它設定 `ALLOWED_HOSTS`、HTTPS 的 `CSRF_TRUSTED_ORIGINS` 與 Site。正式設定信任 Cloudflare 提供的 `X-Forwarded-Proto`，並啟用安全 Cookie。
4. 若要使用 Google 登入，Google OAuth 用戶端須允許 `https://test1.chessoracle-plus-stockfish.date/accounts/google/login/callback/`，Django 的 Google 應用程式須關聯目前的 Site。設定缺漏或衝突時，登入頁仍提供一般帳密表單。

完成首次匯入及路由核對後，啟動完整環境。

```powershell
docker compose --env-file .env.compose --profile tunnel up -d --wait
docker compose --env-file .env.compose --profile tunnel ps
docker compose --env-file .env.compose logs --tail 50 web worker beat
docker compose --env-file .env.compose exec -T worker celery -A config inspect ping
```

若只驗證本機服務，可省略 `--profile tunnel`。網站使用 Gunicorn，依序執行 `migrate`、`collectstatic` 及已指定公開主機時的 Site 更新。網站健康後，Compose 才啟動 worker、Beat 和已啟用的 Tunnel。需要重驗啟動順序時，使用以下停止指令後再執行完整啟動。

對局結束後由 Django 排入賽後分析。Worker 同時監聽 `celery` 和 `chess-review`，Beat 定期恢復派送失敗或已逾期的工作。分析進度與完成結果保存在 PostgreSQL，重開對局時會載入原有結果。

## 停止與資料保留

```powershell
docker compose --env-file .env.compose --profile tunnel down
```

一般 `docker compose down` 會保留 PostgreSQL 和私有檔案的命名 volume。啟用 Tunnel 時，以同一個 profile 停止整組服務。`docker compose down -v` 會刪除此 Compose 專案的命名 volume，包含 PostgreSQL 資料和共用私有檔案。

R2 設定沿用原 bucket，實際匯入涵蓋 SQLite 資料庫紀錄。本機 `media/` 未發現待搬移檔案，專案內也未發現既有 CSV 檔。R2 既有物件仍由原 bucket 管理。網站和 worker 共用 `/app/private-exports`，在靜態檔、媒體和 R2 之外。

## 實測結果

| 項目 | 結果 |
| --- | --- |
| PostgreSQL、Redis | 通過認證式健康檢查，錯誤帳密被拒絕，兩個服務均無主機埠對映。 |
| 網站、靜態檔、Cloudflare | 公開 HTTPS 首頁、登入頁、CSS 與 `/healthz/` 均回應 200。HTTP 轉向同主機的 HTTPS。Tunnel 已註冊連線。 |
| Celery | Worker 回應 `pong`。隔離專案的單一 Beat 派送驗證任務，worker 成功執行。 |
| 啟動故障 | 隔離 Docker 測試分別讓 `migrate`、`collectstatic` 失敗，驗證 Gunicorn、worker、Beat 和 Tunnel 未啟動。另驗證 Redis 未就緒時網站及相依服務不啟動。 |
| 匯入與資料保留 | 已核對 4 個帳號、4 個房間、6 筆棋局及其餘資料表。驗證匯入失敗會回復，且一般 down 再啟動後可讀到匯入紀錄以及 worker 寫入的私有測試檔。 |
| Google OAuth | 已核對 Site、Google 應用程式關聯與登入頁。accounts 測試涵蓋設定缺漏或衝突時的登入頁，以及模擬的 OAuth 流程。完整 Google 帳號登入未實測。 |
| R2 | 已核對原 R2 儲存設定。未上傳實際物件。 |
| 單容器教學 | 以映像的預設教學命令啟動，首頁回應 200。現有開發設定使用帶雜湊的 CSS 路徑，`AccountLayoutTests` 中原本比對無雜湊路徑的兩個子案例未通過。 |

可用以下指令重跑隔離的啟動故障測試。測試會使用當前已建置的映像、替代憑證和獨立 Compose 專案。

```powershell
uv run --locked python tests/test_compose_startup.py
```
