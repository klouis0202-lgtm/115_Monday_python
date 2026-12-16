## Why

公開網站間歇回傳 Cloudflare 502。Windows 和 Docker connector 都註冊在同一 Tunnel，並使用 `http://web:8000`，但 Windows 無法解析 `web`，Docker 網路內則已驗證可連到 Django。

## What Changes

- 確認 Windows 的 Cloudflared 服務只承接 ChessOracle 的公開 route，沒有其他公開 route、私有網路轉送或相依服務。確認 Docker connector 可用後，將 Windows 服務改為手動啟動並正常停止。
- 確認 Windows 服務維持停止，Docker connector 仍維持連線，公開首頁回應 200，兩個未登入房間入口回應 302 並導向登入頁。若公開驗證失敗，先核對 Docker 的 Tunnel 與 Django 狀態，再依現場結果決定是否將 Windows 服務恢復至原本的自動啟動及執行狀態。
- Supersedes 原提案的全程唯讀範圍。這次授權的變更限於上述 Windows 服務。歷史事件仍各自保留待補證據，不作為移除已確認無法連到 origin 的副本之前提。

## Non-Goals

- 排除原始碼、Compose、Cloudflare 路由、DNS、資料與容器生命週期變更。
- 公開驗證使用少量未登入 GET，排除壓測、送出建房表單及使用憑證。

## Impact

- Affected specs: none
- Affected code:
  - New: (none)
  - Modified: (none)
  - Removed: (none)
- Compatibility: 恢復公開網站既有行為。保留 Docker connector 與其 Cloudflare 連線。
