## Why

ChessOracle 群組目前由建立者單獨使用。加入申請讓使用者以代碼找到群組，並由管理員決定成員資格。

## What Changes

- 建立群組時由後端產生唯一代碼。現有群組補發代碼，建立者自動成為管理員，可複製代碼分享。
- 登入者可在「我的群組」輸入代碼申請。管理員可批准或拒絕，批准後申請者才會在「我的群組」看到該群組。
- 在登入後的「我的工作區」右上角新增通知入口，以白點提示未讀通知。管理員收到新申請，申請者收到審核結果。

## Capabilities

### New Capabilities

- `group-membership` 定義群組代碼、加入申請、管理員審核和成員可見性。
- `workspace-notifications` 定義工作區通知入口、收件人和未讀狀態。

### Modified Capabilities

無。

## Impact

- `apps/chess/` 的群組資料模型、遷移、表單、權限、頁面與測試。
- `apps/core/` 的工作區首頁、站內通知及測試。
