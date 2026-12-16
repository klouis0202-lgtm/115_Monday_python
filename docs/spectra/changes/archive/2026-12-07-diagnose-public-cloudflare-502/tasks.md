## 1. 核對部署與事發證據

- [x] 1.1 核對已授權的 Cloudflare 後台或管理者提供的遮蔽資料，記錄公開 hostname 的 DNS 目標、Published application 的 Tunnel ID 和 Service URL、各 connector 的 ID／主機名／狀態。將清單與本機 Docker 日誌比對，辨識 Windows 程序是否屬於同一 Tunnel。比對基準為 Docker Tunnel `a67ced66-534a-438f-9080-3b435fe3b614`、connector `5edd55ef-32ec-4666-9061-f594f3ff3d8a` 及已載入的 `http://web:8000`。完成條件是列出對應關係，或逐項標明管理者仍需提供的欄位。

## 2. 讓 Windows connector 退出 Tunnel

- [x] 2.1 [after: 1.1] 核對 Windows 服務的現有路由、私有網路與相依服務，以及 Docker connector 的連線。將 Windows Cloudflared 服務改為手動啟動並正常停止。以 Windows 服務狀態確認 Manual／Stopped，並以本機程序及原診斷監聽位址確認 Windows connector 已退出。

## 3. 驗證公開網站

- [x] 3.1 [after: 2.1] 確認 Docker connector 維持原識別碼且至少一條連線有效。使用未登入且不跟隨轉址的公開 GET，核對首頁為 200、兩個房間入口為 302 且導向登入頁，記錄 Ray ID。以公開結果與 Docker 請求及錯誤計數核對修正效果。

## 歷史排查紀錄

- 原 1.2 仍缺 Cloudflare 後台紀錄。SJC GET 的 Ray ID 為 `a66445d80de5bffc-SJC`，Paris POST 的時間是 2026-12-07 14:22:12 UTC。兩次各自保留待補資料。
- 原 2.1 和 2.2 的前置排查已記錄 Windows 無法解析 origin，以及 Docker 可連到 origin 的證據。新 2.1 和 3.1 驗證部署修正。
- 原 3.1 的歷史故障歸因與本次修正分開記錄。修正後未登入測試的範圍涵蓋首頁與房間入口。
