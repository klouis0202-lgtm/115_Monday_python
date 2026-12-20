## Why

使用者從房間或群組切換到對局、複盤或試煉時，頂部能使用的入口會改變，有時得先返回工作區才能切換功能。每頁提供相同的入口，能讓使用者直接到達常用功能。

## What Changes

- 在 ChessOracle 面向玩家的網頁頂部依序顯示「我的房間」、「我的群組」、「神諭試煉」和「工作區」。桌面與手機均可直接使用四個入口。
- 「工作區」連到既有工作區首頁。各頁頂部只保留一個「工作區」入口，並保留原本的登出及頁面專屬操作。
- 公開首頁、公開試煉與登入、註冊等訪客可見的網頁也顯示四個入口。訪客點選後使用既有登入流程，完成登入即前往原本選擇的目的地。

## Capabilities

### New Capabilities

### Modified Capabilities

- `shared-core-navigation` 統一玩家網頁的主要導覽入口、目前區塊及登入前後的連結行為。

## Impact

- 涉及 `apps/core/templates/core/`、`apps/core/static/core/css/navigation.css`、`templates/allauth/layouts/base.html` 和 `apps/chess/templates/chess/` 的頁首，以及對應的導覽回歸測試。
- 沿用現有路由及登入流程。變更需要更新部署中的 HTML 模板和導覽樣式。
