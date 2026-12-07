## 1. 憑證及服務啟動

- [x] 1.1 依「獨立 Compose 專案與憑證設定」實作 Compose preserves data and protects credentials。Git 忽略部署環境檔，產生或沿用一致的 Django、PostgreSQL、Redis 憑證及 DATABASE_URL。以新設定、重跑、缺少必要的外部設定及既有資料卷但帳密缺失或不符等情境驗證，輸出只含狀態與欄位名。
- [x] 1.2 [after: 1.1] 實作 Compose gates startup on service readiness 的 PostgreSQL 與 Redis 基礎服務，固定 Compose 專案身分、使用命名資料卷、以正確帳密驗證健康且不發佈主機埠。用隔離的 Compose 專案驗證兩服務健康、驗證拒絕錯誤帳密，並檢查沒有對映埠。
- [x] 1.3 [after: 1.2] 完成「網站健康與公開路由」的網站啟動、就緒端點及 worker、單一 Beat、Tunnel 依賴，讓 Gunicorn 僅在 migrate 和 collectstatic 成功後啟動。以服務時間戳及狀態確認依賴順序，並確認原 Dockerfile 的教學入口可照原方式使用。
- [x] 1.4 [after: 1.3] 完成 Public HTTPS and login work with production settings 的 Django 網域、CSRF、HTTPS 代理設定及安全 Cookie。用受信代理及容器內請求驗證公開主機、HTTP 轉址、HTTPS 無迴圈、首頁及靜態資產，並檢查 Django 正式設定採用的 R2 別名。

## 2. SQLite 匯入

- [x] 2.1 [after: 1.2] 實作「一次性 SQLite 匯入與 Site 核對」的唯讀預檢及備份操作。列出來源遷移、匯入範圍、目標身分及基線，確認目標備份可列出內容；以隔離的目標驗證未預期的非空目標會在寫入前停止。
- [x] 2.2 [after: 2.1] 實作 Existing SQLite data is imported and verified 的一次性匯入，在來源副本和隔離的 PostgreSQL 驗證關聯、自然鍵、紀錄筆數、序列和交易失敗回復。用同一來源再跑時須辨認已匯入的目標並保留既有資料。
- [x] 2.3 [after: 1.4, 2.2, 3.1] 執行實際來源及教室 Compose 目標的預檢、備份與匯入，核對記錄、實體檔案、排程、Django Site 與 Google 設定。比較來源與目標的核對結果並驗證普通登入頁在 OAuth 缺少或衝突時回應 HTTP 200。若預檢發現既有業務資料或會影響既有功能的衝突，保留目標並停止匯入。

## 3. 私有檔案空間

- [x] 3.1 [after: 1.4] 依「私有檔案共用 volume」配置網站和 worker 掛載同一份私有命名 volume。驗證 worker 寫入的測試檔可由網站容器讀取，且路徑未對應至公開 static 或 media 端點。

原 3.1 的 CSV 任務與原 3.2 的下載功能已取消，部署儲存由更新後的 3.1 驗收。


## 4. 課堂驗收與文件

- [x] 4.1 [after: 1.3] 在隔離配置分別注入 migrate 與 collectstatic 失敗。觀察網站非零退出、Gunicorn 未執行、worker、Beat 和 Tunnel 未啟動，並用資料庫或 Redis 不健康的情境驗證網站啟動阻擋。
- [x] 4.2 [after: 2.3, 4.1] 在不影響既有預覽的情況驗證首頁、登入、靜態檔案、PostgreSQL、Redis、worker 回應、單一 Beat 實際派送一筆可辨識的驗證任務，以及共用私有 volume。以一般 docker compose down 再 up 後重驗資料庫紀錄和私有 volume 的測試檔。
- [x] 4.3 [after: 4.2, 4.5] 核對既有 Cloudflare connector、固定網域與路由。只在確認切換情況後驗證公開 HTTPS 能存取首頁、登入及靜態檔案，並記錄 OAuth/R2/HTTPS 的實際測試結果或具體阻礙。
- [x] 4.4 [after: 4.3] 完成 Operations and verification are reproducible。對照實際 Compose 命令核對首次設定與匯入、啟停與狀態、Cloudflare 路由、備份與檔案盤點步驟，以及一般 down 及 down -v 的差異。檢查教學入口和無關的工作區變更仍保留，記錄每項驗收結果。
- [x] 4.5 [after: 3.1] 依「使用者指定公開主機」移除部署預設的公開網域，讓 CLASSROOM_PUBLIC_HOST 驅動 Public HTTPS and login work with production settings 的 Django 主機、CSRF 和 Tunnel。以未設定的本機配置和指定主機配置驗證允許主機、HTTPS CSRF 來源及 Site。既有 token 只交給明確啟動的 Tunnel 容器。
