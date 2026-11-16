## Summary

將 chess app 模板中的 CSS 與 JavaScript 拆成 Django 靜態檔案，維持目前頁面外觀與互動。

## Motivation

樣式及棋盤操作程式混在模板中，使頁面結構與前端程式難以閱讀及維護。

## Proposed Solution

將共用深色樣式和對局頁專用樣式移入 chess 的 CSS 目錄，將棋盤互動程式移入 JS 目錄，並以 Django 靜態檔案標籤引用。保留模板產生的動態資料與現有載入順序。

## Impact

- Affected specs: chess-static-assets（新增靜態資源及既有互動的契約）
- Affected code:
  - Modified: apps/chess/templates/chess/game_detail.html
  - Modified: apps/chess/templates/chess/partials/dark_theme.html
  - New: apps/chess/static/chess/css/、apps/chess/static/chess/js/
  - Removed: 無
