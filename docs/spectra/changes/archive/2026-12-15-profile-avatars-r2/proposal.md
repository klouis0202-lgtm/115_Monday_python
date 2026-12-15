## Why

ChessOracle 帳號目前可修改顯示名稱。新增自訂大頭貼後，登入使用者可以在個人資料頁管理自己的頭像，正式環境由 Cloudflare R2 保存圖片。

## What Changes

- 新增登入後的工作區首頁，沿用現有色調，提供「修改個人資料」、「我的房間」及「我的群組」三個入口。

- 在「我的房間」提供「編輯個人資料」入口。登入使用者可以在同一頁修改顯示名稱，以及上傳、更換或移除自己的大頭貼。
- 在個人資料頁和「我的房間」顯示目前的大頭貼。未設定圖片的帳號顯示預設頭像。
- 上傳時驗證並轉換圖片。正式環境沿用既有 R2 儲存；本機開發使用既有的本機儲存。
- 上傳被拒絕或儲存失敗時，顯示可供使用者處理的訊息，並保留原有頭像。

## Capabilities

### New Capabilities

- `profile-avatars` 讓登入使用者管理及查看自己的大頭貼，並定義檔案格式、存取權限及更新失敗時的行為。

- "workspace-home" 定義登入後的預設首頁及三個工作區入口。

### Modified Capabilities

無。

## Impact

- apps/core/ 的工作區首頁及 config/settings/base.py 的登入後導向。

- `apps/accounts/` 的個人資料模型、資料庫遷移、表單及路由。
- `templates/account/display_name.html` 與 `apps/chess/templates/chess/room_list.html` 的個人資料入口及頭像。
- `config/settings/prod.py` 與 `config/settings/dev.py` 已定義的 `user_uploads` 儲存，圖片處理依賴由 `pyproject.toml` 與 `uv.lock` 管理。

